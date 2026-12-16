import io
import json
import re

import pypdf
import pytest

from contracts.render import (
    TEMPLATES_DIR,
    UnknownTemplateVersion,
    UnsupportedCharacters,
    build_context,
    render_contract,
)
from tests.conftest import GOLDEN_DIR, contract

PAYLOADS = ["basic", "exclusive"]


def pdf_text(pdf: bytes) -> str:
    reader = pypdf.PdfReader(io.BytesIO(pdf))
    text = "\n".join(page.extract_text() for page in reader.pages)
    # Normalize whitespace so line-wrapping noise from text extraction doesn't matter.
    return re.sub(r"\s+", " ", text).strip()


def pdf_fonts(pdf: bytes) -> set[str]:
    reader = pypdf.PdfReader(io.BytesIO(pdf))
    names = set()
    for page in reader.pages:
        fonts = page["/Resources"].get("/Font", {})
        for ref in fonts.values():
            base = str(ref.get_object()["/BaseFont"])
            names.add(base.split("+", 1)[-1].lstrip("/"))
    return names


@pytest.mark.parametrize("name", PAYLOADS)
def test_golden_text(name, update_golden):
    text = pdf_text(render_contract(contract(name)))
    golden = GOLDEN_DIR / f"{name}.txt"
    if update_golden:
        golden.write_text(text + "\n", encoding="utf-8")
    assert golden.exists(), "run pytest --update-golden once to create the golden file"
    assert text == golden.read_text(encoding="utf-8").strip()


@pytest.mark.parametrize("name", PAYLOADS)
def test_render_is_byte_identical(name):
    first = render_contract(contract(name))
    second = render_contract(contract(name))
    assert first == second


@pytest.mark.parametrize("name", PAYLOADS)
def test_template_sample_matches_payload(name):
    """The sample JSON the template falls back to (for editing in typst.app) must match the payload fixture."""
    sample = json.loads((TEMPLATES_DIR / "v1" / f"sample-{name}.json").read_text(encoding="utf-8"))
    assert sample == json.loads(json.dumps(build_context(contract(name)), ensure_ascii=False))


def test_accented_latin_name_prints():
    text = pdf_text(render_contract(contract("basic", buyer__legal_name="Zoë Núñez-Łukasik")))
    assert "Zoë Núñez-Łukasik" in text


def test_non_latin_name_is_rejected():
    with pytest.raises(UnsupportedCharacters) as err:
        render_contract(contract("basic", buyer__legal_name="Иван Петров"))
    assert err.value.field == "buyer.legal_name"


def test_markup_in_name_prints_literally():
    name = "*Bold* #eval(\"1\") $x$ [link] _u_"
    text = pdf_text(render_contract(contract("basic", buyer__legal_name=name)))
    assert name in text


def test_exclusive_clause_only_for_exclusive():
    basic = pdf_text(render_contract(contract("basic")))
    exclusive = pdf_text(render_contract(contract("exclusive")))
    marker = "the Licensor will not grant any new license to use the Beat to anyone else"
    assert marker in exclusive
    assert marker not in basic
    assert "Non-Exclusive Beat License Agreement" in basic
    assert "Non-Exclusive" not in exclusive


def test_none_limit_prints_unlimited():
    text = pdf_text(render_contract(contract("basic", license__distribution_copies_limit=None)))
    assert "Distribution copies Unlimited" in text


def test_licensor_legal_name_is_optional():
    text = pdf_text(render_contract(contract("basic", license__licensor__legal_name="Jane Doe")))
    assert "Jane Doe" in text
    assert "Quodis Beats" in text


def test_only_bundled_fonts_are_used():
    fonts = pdf_fonts(render_contract(contract("exclusive")))
    assert fonts and all(f.startswith("NotoSerif") for f in fonts), fonts


def test_sample_watermark():
    data = contract("basic")
    assert "SAMPLE" in pdf_text(render_contract(data, sample=True))
    assert "SAMPLE" not in pdf_text(render_contract(data))


def test_unknown_template_version():
    with pytest.raises(UnknownTemplateVersion):
        render_contract(contract("basic", license__contract_template_version="v99"))


def test_template_previews_without_inputs():
    """typst.app and the Typst CLI open the template with no inputs; it must fall back to the sample."""
    import typst

    from contracts.render import FONTS_DIR

    pdf = typst.compile(
        str(TEMPLATES_DIR / "v1" / "contract.typ"),
        root=str(TEMPLATES_DIR),
        font_paths=[str(FONTS_DIR)],
        ignore_system_fonts=True,
    )
    assert "Jordan Rivera" in pdf_text(pdf)


def test_state_venue_reads_the_state():
    text = pdf_text(render_contract(contract("basic", license__licensor__venue="State of New York")))
    assert "courts located in the State of New York" in text
    county = pdf_text(render_contract(contract("basic")))
    assert "courts located in New York County, New York" in county
