from fastapi import HTTPException
from fastapi.testclient import TestClient

import auth
import main
from config import settings

SECRET = "test-secret-value"


def make_client(monkeypatch, secret=SECRET):
    monkeypatch.setattr(settings, "CONTRACT_HANDLER_SECRET", secret)
    monkeypatch.setattr(main, "generate_license_pdf", lambda *a, **k: b"%PDF")
    monkeypatch.setattr(main, "upload_pdf_to_dbx", lambda *a, **k: "https://dbx/test.pdf")

    def fake_decode(token):
        if token == "good-user-token":
            return {"sub": "user-1"}
        raise HTTPException(status_code=401, detail="Invalid token")

    monkeypatch.setattr(auth, "decode_supabase_jwt", fake_decode)
    return TestClient(main.app)


BODY = {"beat_id": "b1", "purchase_id": "00000000-0000-0000-0000-000000000000"}


def test_internal_key_accepted(monkeypatch):
    c = make_client(monkeypatch)
    r = c.post("/purchase", json=BODY, headers={"X-Internal-Key": SECRET})
    assert r.status_code == 200
    assert r.json() == {"license_id": "34", "pdf_url": "https://dbx/test.pdf"}


def test_wrong_internal_key_rejected(monkeypatch):
    c = make_client(monkeypatch)
    r = c.post("/purchase", json=BODY, headers={"X-Internal-Key": "nope"})
    assert r.status_code == 401


def test_wrong_key_does_not_fall_back_to_user_token(monkeypatch):
    c = make_client(monkeypatch)
    r = c.post(
        "/purchase",
        json=BODY,
        headers={"X-Internal-Key": "nope", "Authorization": "Bearer good-user-token"},
    )
    assert r.status_code == 401


def test_secret_unset_disables_internal_key(monkeypatch):
    c = make_client(monkeypatch, secret="")
    r = c.post("/purchase", json=BODY, headers={"X-Internal-Key": ""})
    assert r.status_code == 401


def test_no_credentials_rejected(monkeypatch):
    c = make_client(monkeypatch)
    assert c.post("/purchase", json=BODY).status_code == 401


def test_user_token_still_works(monkeypatch):
    c = make_client(monkeypatch)
    r = c.post(
        "/purchase",
        json={"beat_id": "b1"},
        headers={"Authorization": "Bearer good-user-token"},
    )
    assert r.status_code == 200


def test_bad_user_token_rejected(monkeypatch):
    c = make_client(monkeypatch)
    r = c.post("/purchase", headers={"Authorization": "Bearer bad"})
    assert r.status_code == 401


def test_internal_key_not_accepted_on_other_routes(monkeypatch):
    c = make_client(monkeypatch)
    r = c.get("/audio/1", headers={"X-Internal-Key": SECRET})
    assert r.status_code in (401, 403)
