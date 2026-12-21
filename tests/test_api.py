from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import main

FAQ = Path(__file__).parent.parent / "sample_data" / "company_faq.txt"


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "DB_PATH", tmp_path / "test.db")
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("APP_API_KEY", raising=False)
    with TestClient(main.app) as c:
        yield c


def upload(client, name="faq.txt", data=None):
    return client.post("/api/documents", files={"file": (name, data or FAQ.read_bytes())})


def test_upload_ask_history_delete(client):
    doc_id = upload(client).json()["document_id"]
    body = client.post("/api/ask", json={"question": "How many annual leave days?"}).json()
    assert "18 days" in body["answer"]
    assert body["sources"][0]["filename"] == "faq.txt"
    assert len(client.get("/api/history").json()) == 1
    assert client.delete(f"/api/documents/{doc_id}").status_code == 200
    assert client.delete(f"/api/documents/{doc_id}").status_code == 404
    assert client.get("/api/documents").json() == []


def test_unrelated_question_has_no_sources(client):
    upload(client)
    body = client.post("/api/ask", json={"question": "What is the capital of France?"}).json()
    assert body["sources"] == []


def test_bm25_ranks_the_right_document_first(client):
    upload(client, "parking.txt", b"Parking permits are issued by reception.")
    upload(client, "travel.txt", b"Flights must be booked through the travel portal.")
    assert main.retrieve("Where do I get a parking permit?")[0][1] == "parking.txt"


@pytest.mark.parametrize("name,data,status", [
    ("a.pdf", b"x", 400), ("a.txt", b"   ", 400), ("a.txt", b"\xff\xfe\xff", 400),
    ("a.txt", b"x" * 2_000_001, 413),
], ids=["pdf", "blank", "not-utf8", "too-large"])
def test_bad_uploads(client, name, data, status):
    assert upload(client, name, data).status_code == status


def test_api_key(client, monkeypatch):
    monkeypatch.setenv("APP_API_KEY", "s3cret")
    assert client.get("/api/documents").status_code == 401
    assert client.get("/api/documents", headers={"X-API-Key": "s3cret"}).status_code == 200
