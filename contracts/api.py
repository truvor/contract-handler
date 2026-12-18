"""Contract endpoints the store calls from its server."""

from __future__ import annotations

import logging
from typing import Annotated

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse, Response
from pydantic import BaseModel

from auth import verify_internal
from contracts.models import ContractData, ContractPreviewRequest
from contracts.render import (
    UnknownTemplateVersion,
    UnsupportedCharacters,
    render_contract,
)
from contracts.storage import (
    AlreadyExists,
    ContractStorage,
    StorageError,
    StoredContract,
    contract_pathname,
    get_storage,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/contracts", dependencies=[Depends(verify_internal)])


class ContractResponse(BaseModel):
    contract_number: str
    pdf_pathname: str
    sha256: str
    size: int
    template_version: str
    created: bool


def _render_error(err: Exception) -> JSONResponse:
    if isinstance(err, UnsupportedCharacters):
        return JSONResponse(
            status_code=422, content={"code": "unsupported_characters", "field": err.field}
        )
    return JSONResponse(status_code=422, content={"code": "unknown_template_version"})


def _store(data: ContractData, storage: ContractStorage) -> StoredContract:
    version = data.license.contract_template_version
    pathname = contract_pathname(data.purchase_id, data.contract_number, version)
    existing = storage.get(pathname)
    if existing is not None:
        return existing
    pdf = render_contract(data)
    try:
        return storage.put_new(pathname, pdf)
    except AlreadyExists:
        # Two retries raced; the first one's file wins.
        stored = storage.get(pathname)
        if stored is None:
            raise StorageError("File vanished after AlreadyExists")
        return stored


@router.post("", response_model=ContractResponse)
def create_contract(data: ContractData, storage: Annotated[ContractStorage, Depends(get_storage)]):
    """Render and store a purchase's contract. Repeating the call returns the same file."""
    try:
        stored = _store(data, storage)
    except (UnsupportedCharacters, UnknownTemplateVersion) as err:
        logger.warning("contract %s rejected: %s", data.purchase_id, type(err).__name__)
        return _render_error(err)
    except StorageError as err:
        logger.error("contract %s storage failed: %s", data.purchase_id, err)
        return JSONResponse(status_code=502, content={"code": "storage_error"})
    return ContractResponse(
        contract_number=data.contract_number,
        pdf_pathname=stored.pathname,
        sha256=stored.sha256,
        size=stored.size,
        template_version=data.license.contract_template_version,
        created=stored.created,
    )


@router.post("/preview", response_class=Response)
def preview_contract(body: ContractPreviewRequest):
    """A watermarked sample contract for one tier. Nothing is stored."""
    try:
        pdf = render_contract(body.to_contract(), sample=True)
    except (UnsupportedCharacters, UnknownTemplateVersion) as err:
        return _render_error(err)
    return Response(
        content=pdf,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'inline; filename="sample-{body.license.tier_slug}.pdf"',
            "Cache-Control": "private, max-age=0",
        },
    )
