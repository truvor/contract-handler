import os
import uuid

import pytest

from contracts.storage import (
    AlreadyExists,
    BlobContractStorage,
    MemoryContractStorage,
    contract_pathname,
)

PURCHASE_ID = uuid.UUID("3f1c2a9e-8b7d-4c6e-9a1f-2b3c4d5e6f70")


def test_contract_pathname():
    assert (
        contract_pathname(PURCHASE_ID, "QB-2026-000042", "v1")
        == f"contracts/{PURCHASE_ID}/QB-2026-000042-v1.pdf"
    )


def test_memory_put_get():
    storage = MemoryContractStorage()
    assert storage.get("contracts/a.pdf") is None
    stored = storage.put_new("contracts/a.pdf", b"%PDF-1")
    assert stored.created is True
    assert stored.size == 6
    again = storage.get("contracts/a.pdf")
    assert again is not None
    assert again.created is False
    assert again.sha256 == stored.sha256


def test_memory_never_overwrites():
    storage = MemoryContractStorage()
    storage.put_new("contracts/a.pdf", b"first")
    with pytest.raises(AlreadyExists):
        storage.put_new("contracts/a.pdf", b"second")
    assert storage.files["contracts/a.pdf"] == b"first"


@pytest.mark.skipif(
    not os.environ.get("BLOB_READ_WRITE_TOKEN"), reason="needs BLOB_READ_WRITE_TOKEN"
)
def test_blob_round_trip():
    storage = BlobContractStorage()
    pathname = f"contracts/test-{uuid.uuid4()}/round-trip.pdf"
    assert storage.get(pathname) is None
    stored = storage.put_new(pathname, b"%PDF-test")
    assert storage.get(pathname).sha256 == stored.sha256
    with pytest.raises(AlreadyExists):
        storage.put_new(pathname, b"%PDF-other")
