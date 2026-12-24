import io
import uuid

import pypdf
import pytest
from fastapi.testclient import TestClient

from config import settings
from contracts import api
from contracts.storage import MemoryContractStorage, StorageError, get_storage
from main import app
from tests.conftest import load_payload

KEY = "test-internal-key"
HEADERS = {"X-Internal-Key": KEY}


@pytest.fixture
def storage(monkeypatch):
    monkeypatch.setattr(settings, "CONTRACT_HANDLER_SECRET", KEY)
    memory = MemoryContractStorage()
    app.dependency_overrides[get_storage] = lambda: memory
    yield memory
    app.dependency_overrides.clear()


@pytest.fixture
def client(storage):
    return TestClient(app)


@pytest.fixture
def render_spy(monkeypatch):
    calls = []
    real = api.render_contract

    def spy(data, **kwargs):
        calls.append((data.purchase_id, kwargs))
        return real(data, **kwargs)

    monkeypatch.setattr(api, "render_contract", spy)
    return calls


def text_of(pdf: bytes) -> str:
    reader = pypdf.PdfReader(io.BytesIO(pdf))
    return " ".join(page.extract_text() for page in reader.pages)


def test_requires_internal_key(client):
    assert client.post("/contracts", json=load_payload("basic")).status_code == 401
    assert (
        client.post(
            "/contracts",
            json=load_payload("basic"),
            headers={"Authorization": "Bearer some.jwt.token"},
        ).status_code
        == 401
    )
    assert (
        client.post(
            "/contracts", json=load_payload("basic"), headers={"X-Internal-Key": "wrong"}
        ).status_code
        == 401
    )


def test_rejects_unknown_field(client):
    body = load_payload("basic") | {"surprise": True}
    assert client.post("/contracts", json=body, headers=HEADERS).status_code == 422


def test_rejects_naive_datetime(client):
    body = load_payload("basic")
    body["purchased_at"] = "2026-12-16T15:00:00"
    assert client.post("/contracts", json=body, headers=HEADERS).status_code == 422


@pytest.mark.parametrize("name", ["basic", "exclusive"])
def test_creates_then_returns_same_file(client, storage, render_spy, name):
    body = load_payload(name)
    first = client.post("/contracts", json=body, headers=HEADERS)
    assert first.status_code == 200
    data = first.json()
    assert data["created"] is True
    assert data["pdf_pathname"].startswith(f"contracts/{body['purchase_id']}/")
    assert data["template_version"] == body["license"]["contract_template_version"]
    pdf = storage.files[data["pdf_pathname"]]
    text = text_of(pdf)
    assert body["buyer"]["legal_name"] in text
    assert body["beat"]["title"] in text

    second = client.post("/contracts", json=body, headers=HEADERS)
    assert second.status_code == 200
    assert second.json() | {"created": True} == data
    assert second.json()["created"] is False
    assert len(render_spy) == 1


def test_different_purchase_gets_different_path(client):
    body = load_payload("basic")
    first = client.post("/contracts", json=body, headers=HEADERS).json()
    body["purchase_id"] = str(uuid.uuid4())
    second = client.post("/contracts", json=body, headers=HEADERS).json()
    assert first["pdf_pathname"] != second["pdf_pathname"]


def test_unsupported_characters(client, storage):
    body = load_payload("basic")
    body["buyer"]["legal_name"] = "李小龙"
    response = client.post("/contracts", json=body, headers=HEADERS)
    assert response.status_code == 422
    assert response.json() == {"code": "unsupported_characters", "field": "buyer.legal_name"}
    assert storage.files == {}


def test_unknown_template_version(client):
    body = load_payload("basic")
    body["license"]["contract_template_version"] = "v99"
    response = client.post("/contracts", json=body, headers=HEADERS)
    assert response.status_code == 422
    assert response.json() == {"code": "unknown_template_version"}


def test_storage_error_is_502(client, storage, monkeypatch):
    def fail(pathname, pdf):
        raise StorageError("down")

    monkeypatch.setattr(storage, "put_new", fail)
    response = client.post("/contracts", json=load_payload("basic"), headers=HEADERS)
    assert response.status_code == 502
    assert response.json() == {"code": "storage_error"}


def preview_body(name="basic"):
    payload = load_payload(name)
    return {"license": payload["license"], "beat": payload["beat"]}


def test_preview_requires_internal_key(client):
    assert client.post("/contracts/preview", json=preview_body()).status_code == 401


def test_preview_returns_sample_pdf(client, storage):
    response = client.post("/contracts/preview", json=preview_body(), headers=HEADERS)
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/pdf"
    assert response.headers["content-disposition"] == 'inline; filename="sample-basic.pdf"'
    assert response.headers["cache-control"] == "private, max-age=0"
    text = text_of(response.content)
    assert "SAMPLE" in text
    assert "QB-SAMPLE" in text
    assert "Sample Buyer" in text
    assert storage.files == {}


def test_preview_is_deterministic(client):
    first = client.post("/contracts/preview", json=preview_body("exclusive"), headers=HEADERS)
    second = client.post("/contracts/preview", json=preview_body("exclusive"), headers=HEADERS)
    assert first.content == second.content


def test_preview_requires_license(client):
    body = preview_body()
    del body["license"]
    assert client.post("/contracts/preview", json=body, headers=HEADERS).status_code == 422


def test_legacy_purchase_is_gone(client):
    assert client.post("/purchase", headers={"X-Internal-Key": "x"}).status_code == 404
