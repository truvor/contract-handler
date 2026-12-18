"""Render a license contract PDF from a versioned Typst template.

The same ContractData always gives the same bytes: fonts come only from
fonts/, and the PDF creation date is fixed to the purchase time.
"""

from __future__ import annotations

import calendar
import json
from datetime import date, timezone
from functools import lru_cache
from pathlib import Path
from typing import Any

import typst
from fontTools.ttLib import TTFont

from contracts.models import ContractData

BASE_DIR = Path(__file__).resolve().parent.parent
TEMPLATES_DIR = BASE_DIR / "templates" / "license"
FONTS_DIR = BASE_DIR / "fonts"


class UnknownTemplateVersion(Exception):
    def __init__(self, version: str):
        super().__init__(f"Unknown contract template version: {version}")
        self.version = version


class UnsupportedCharacters(Exception):
    """A free-text field has characters the bundled Latin fonts can't draw."""

    def __init__(self, field: str, chars: str):
        super().__init__(f"{field} has unsupported characters: {chars!r}")
        self.field = field
        self.chars = chars


@lru_cache(maxsize=1)
def _covered_codepoints() -> frozenset[int]:
    """Characters that every bundled font can draw (Regular, Bold, Italic)."""
    sets = []
    for path in sorted(FONTS_DIR.glob("*.ttf")):
        font = TTFont(path, lazy=True)
        sets.append(set(font.getBestCmap()))
        font.close()
    if not sets:
        raise RuntimeError(f"No fonts found in {FONTS_DIR}")
    return frozenset(set.intersection(*sets))


def check_characters(data: ContractData) -> None:
    covered = _covered_codepoints()
    fields = {
        "buyer.legal_name": data.buyer.legal_name,
        "beat.title": data.beat.title,
        "license.name": data.license.name,
        "license.licensor.name": data.license.licensor.name,
        "license.licensor.legal_name": data.license.licensor.legal_name or "",
        "license.licensor.governing_law": data.license.licensor.governing_law,
        "license.licensor.venue": data.license.licensor.venue,
    }
    for field, value in fields.items():
        missing = sorted({ch for ch in value if ord(ch) not in covered})
        if missing:
            raise UnsupportedCharacters(field, "".join(missing))


def _add_months(start: date, months: int) -> date:
    month_index = start.month - 1 + months
    year = start.year + month_index // 12
    month = month_index % 12 + 1
    day = min(start.day, calendar.monthrange(year, month)[1])
    return date(year, month, day)


def _format_date(value: date) -> str:
    return f"{calendar.month_name[value.month]} {value.day}, {value.year}"


def _format_money(cents: int, currency: str) -> str:
    amount = f"{cents // 100:,}.{cents % 100:02d}"
    return f"${amount}" if currency.upper() == "USD" else f"{amount} {currency.upper()}"


def _format_limit(value: int | None) -> str:
    if value is None:
        return "Unlimited"
    if value == 0:
        return "Not permitted"
    return f"{value:,}"


SAMPLE_CONTRACT_NUMBER = "QB-SAMPLE"


def build_context(data: ContractData, *, sample: bool = False) -> dict[str, Any]:
    """Everything the template reads: the payload plus preformatted values."""
    lic = data.license
    term_end = (
        _add_months(data.contract_date, lic.term_months) if lic.term_months is not None else None
    )
    licensor = lic.licensor
    files = {"mp3": "MP3", "wav": "WAV", "stems": "Trackout stems (zip)"}
    return {
        "data": json.loads(data.model_dump_json()),
        "display": {
            "contract_number": SAMPLE_CONTRACT_NUMBER if sample else data.contract_number,
            "contract_date": _format_date(data.contract_date),
            "accepted_at": data.acceptance.accepted_at.astimezone(timezone.utc).strftime(
                "%Y-%m-%d %H:%M:%S UTC"
            ),
            "licensor": licensor.name
            + (f" ({licensor.legal_name})" if licensor.legal_name else ""),
            "price_paid": _format_money(lic.price_paid_cents, lic.currency),
            "files": [files[d] for d in lic.deliverables],
            "credit_line": lic.credit_format.replace("{producer_alias}", licensor.name),
            "buyer_publishing_pct": 100 - lic.producer_publishing_pct,
            "term": f"{lic.term_months} months" if lic.term_months else "No expiry",
            "term_end": _format_date(term_end) if term_end else None,
            "limits": {
                "distribution_copies": _format_limit(lic.distribution_copies_limit),
                "paid_audio_streams": _format_limit(lic.paid_audio_streams_limit),
                "free_downloads": _format_limit(lic.free_downloads_limit),
                "music_videos": _format_limit(lic.music_videos_limit),
                "monetized_video_streams": _format_limit(lic.monetized_video_streams_limit),
                "radio_stations": _format_limit(lic.radio_stations_limit),
                "for_profit_performances": "Non-profit only"
                if lic.for_profit_performances_limit == 0
                else _format_limit(lic.for_profit_performances_limit),
            },
        },
    }


def template_path(version: str) -> Path:
    path = TEMPLATES_DIR / version / "contract.typ"
    if not path.is_file():
        raise UnknownTemplateVersion(version)
    return path


def render_contract(data: ContractData, *, sample: bool = False) -> bytes:
    path = template_path(data.license.contract_template_version)
    check_characters(data)
    context = build_context(data, sample=sample)
    return typst.compile(
        str(path),
        root=str(TEMPLATES_DIR),
        font_paths=[str(FONTS_DIR)],
        ignore_system_fonts=True,
        sys_inputs={
            "context": json.dumps(context, ensure_ascii=False, sort_keys=True),
            "sample": "1" if sample else "0",
        },
        timestamp=int(data.purchased_at.timestamp()),
    )
