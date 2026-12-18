"""Private storage for contract PDFs, one file per purchase, never overwritten.

Production uses the store's private Vercel Blob store (`quodis-beats-private`)
connected to this project. The store signs download URLs itself, so this
module only writes and reads pathnames.
"""

from __future__ import annotations

import hashlib
from functools import lru_cache
from typing import NamedTuple, Protocol
from uuid import UUID


class AlreadyExists(Exception):
    def __init__(self, pathname: str):
        super().__init__(f"A contract already exists at {pathname}")
        self.pathname = pathname


class StorageError(Exception):
    """The storage backend failed (network, credentials, store)."""


class StoredContract(NamedTuple):
    pathname: str
    sha256: str
    size: int
    created: bool


def contract_pathname(purchase_id: UUID, contract_number: str, template_version: str) -> str:
    return f"contracts/{purchase_id}/{contract_number}-{template_version}.pdf"


def _sha256(pdf: bytes) -> str:
    return hashlib.sha256(pdf).hexdigest()


class ContractStorage(Protocol):
    def get(self, pathname: str) -> StoredContract | None: ...

    def put_new(self, pathname: str, pdf: bytes) -> StoredContract:
        """Store a new file. Raises AlreadyExists if the pathname is taken."""
        ...


class MemoryContractStorage:
    """In-memory storage for tests."""

    def __init__(self) -> None:
        self.files: dict[str, bytes] = {}

    def get(self, pathname: str) -> StoredContract | None:
        pdf = self.files.get(pathname)
        if pdf is None:
            return None
        return StoredContract(pathname, _sha256(pdf), len(pdf), created=False)

    def put_new(self, pathname: str, pdf: bytes) -> StoredContract:
        if pathname in self.files:
            raise AlreadyExists(pathname)
        self.files[pathname] = pdf
        return StoredContract(pathname, _sha256(pdf), len(pdf), created=True)


class BlobContractStorage:
    """Private Vercel Blob storage.

    Credentials come from the store connection (OIDC + BLOB_STORE_ID) on Vercel,
    or from BLOB_READ_WRITE_TOKEN locally.
    """

    def get(self, pathname: str) -> StoredContract | None:
        from vercel.blob import BlobError, BlobNotFoundError
        from vercel.blob.sync import get_blob

        try:
            result = get_blob(pathname, access="private")
        except BlobNotFoundError:
            return None
        except BlobError as err:
            raise StorageError(f"Blob read failed ({err.code})") from err
        return StoredContract(pathname, _sha256(result.body), len(result.body), created=False)

    def put_new(self, pathname: str, pdf: bytes) -> StoredContract:
        from vercel.blob import BlobError
        from vercel.blob.sync import put_blob

        try:
            put_blob(
                pathname,
                pdf,
                access="private",
                content_type="application/pdf",
                add_random_suffix=False,
                allow_overwrite=False,
            )
        except BlobError as err:
            # Blob answers a taken pathname with a generic 400, so check for it.
            if self.get(pathname) is not None:
                raise AlreadyExists(pathname) from err
            raise StorageError(f"Blob write failed ({err.code})") from err
        return StoredContract(pathname, _sha256(pdf), len(pdf), created=True)


@lru_cache(maxsize=1)
def get_storage() -> ContractStorage:
    """FastAPI dependency; tests override it with MemoryContractStorage."""
    return BlobContractStorage()
