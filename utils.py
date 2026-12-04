from functools import lru_cache
from io import BytesIO
from typing import Literal

import dropbox
import httpx
from dropbox import files
from pydantic.types import FilePath
from reportlab.lib.pagesizes import LETTER
from reportlab.pdfgen import canvas

from config import settings


def iter_file(file_path: FilePath, chunk_size=1024 * 1024):
    if not file_path.is_file():
        raise FileNotFoundError(f"File not found: {file_path}")

    with open(file_path, "rb") as f:
        while chunk := f.read(chunk_size):
            yield chunk


async def stream_remote_audio(url):
    async with httpx.AsyncClient() as client:
        async with client.stream("GET", url) as r:
            async for chunk in r.aiter_bytes():
                yield chunk


def generate_license_pdf(
    license_id: str, legal_name: str, storage: Literal["local", "dbx"] = "local"
) -> bytes:
    buffer = BytesIO()
    c = canvas.Canvas(buffer, pagesize=LETTER)

    text = c.beginText(40, 750)
    text.textLine("BEAT LICENSE AGREEMENT")
    text.textLine("")
    text.textLine(f"Licensee: {legal_name}")
    text.textLine(f"License ID: {license_id}")
    text.textLine("")
    text.textLine("This agreement is executed electronically.")
    text.textLine(f"Accepted electronically by {legal_name}.")

    c.drawText(text)
    c.showPage()
    c.save()

    buffer.seek(0)
    return buffer.read()


@lru_cache(maxsize=1)
def get_dropbox_client() -> dropbox.Dropbox:
    """Return a cached Dropbox client.

    With DROPBOX_REFRESH_TOKEN set, the SDK exchanges it for a fresh access
    token whenever the current one is missing or expired, so uploads keep
    working past the ~4h lifetime of short-lived "sl." tokens.
    """
    if settings.DROPBOX_REFRESH_TOKEN:
        if not (settings.DROPBOX_APP_KEY and settings.DROPBOX_APP_SECRET):
            raise RuntimeError(
                "DROPBOX_REFRESH_TOKEN requires DROPBOX_APP_KEY and DROPBOX_APP_SECRET"
            )
        return dropbox.Dropbox(
            oauth2_refresh_token=settings.DROPBOX_REFRESH_TOKEN,
            app_key=settings.DROPBOX_APP_KEY,
            app_secret=settings.DROPBOX_APP_SECRET,
        )

    if settings.DROPBOX_TOKEN:
        return dropbox.Dropbox(settings.DROPBOX_TOKEN)

    raise RuntimeError(
        "Dropbox is not configured: set DROPBOX_REFRESH_TOKEN, DROPBOX_APP_KEY "
        "and DROPBOX_APP_SECRET"
    )


def upload_pdf_to_dbx(pdf_bytes: bytes, license_id: str) -> str:
    dbx = get_dropbox_client()
    FILE_PATH = f"/{license_id}.pdf"
    dbx.files_upload(pdf_bytes, FILE_PATH, mode=files.WriteMode.overwrite)

    shared_link = dbx.sharing_create_shared_link(FILE_PATH)
    return shared_link.url.replace("&dl=0", "&dl=1")
