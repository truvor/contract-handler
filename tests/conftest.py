import json
import pathlib

import pytest

from contracts.models import ContractData

TESTS_DIR = pathlib.Path(__file__).parent
PAYLOADS_DIR = TESTS_DIR / "payloads"
GOLDEN_DIR = TESTS_DIR / "golden"


def pytest_addoption(parser):
    parser.addoption(
        "--update-golden",
        action="store_true",
        default=False,
        help="Rewrite tests/golden/*.txt from the current template output.",
    )


@pytest.fixture
def update_golden(request):
    return request.config.getoption("--update-golden")


def load_payload(name: str) -> dict:
    return json.loads((PAYLOADS_DIR / f"{name}.json").read_text(encoding="utf-8"))


def contract(name: str, **changes) -> ContractData:
    """Load a payload fixture, apply dotted-path changes, and validate it."""
    raw = load_payload(name)
    for path, value in changes.items():
        node = raw
        *parents, leaf = path.split("__")
        for key in parents:
            node = node[key]
        node[leaf] = value
    return ContractData.model_validate(raw)
