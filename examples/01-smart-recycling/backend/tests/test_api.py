"""Jalankan dari folder backend: pytest -q  (butuh MySQL, model terlatih, dan vector DB)."""
import io, sys, uuid
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pytest
from PIL import Image
from run import app
import classifier, rag


@pytest.fixture(scope="module")
def client():
    return app.test_client()


@pytest.fixture(scope="module")
def headers(client):
    u = "t_" + uuid.uuid4().hex[:8]
    assert client.post("/api/register", json={"username": u, "password": "secret123"}).status_code == 201
    token = client.post("/api/login", json={"username": u, "password": "secret123"}).get_json()["token"]
    return {"Authorization": f"Bearer {token}"}


def test_login_wrong_password(client):
    assert client.post("/api/login", json={"username": "nobody", "password": "x"}).status_code == 401


def test_requires_token(client):
    assert client.get("/api/history").status_code == 401


def test_predict_format(client, headers):
    buf = io.BytesIO()
    Image.new("RGB", (300, 300), (120, 80, 40)).save(buf, "JPEG")
    buf.seek(0)
    r = client.post("/api/predict-image", headers=headers, data={"image": (buf, "x.jpg")},
                    content_type="multipart/form-data")
    d = r.get_json()
    assert r.status_code == 200 and d["class"] in classifier.classes and 0 <= d["confidence"] <= 1


def test_predict_rejects_non_image(client, headers):
    r = client.post("/api/predict-image", headers=headers,
                    data={"image": (io.BytesIO(b"bukan gambar"), "x.jpg")}, content_type="multipart/form-data")
    assert r.status_code == 400


def test_rag_retrieve():
    hits = rag.retrieve("How do I recycle a plastic bottle?")
    assert hits and all({"text", "source"} <= h.keys() for h in hits)


def test_chat_requires_question(client, headers):
    assert client.post("/api/chat", headers=headers, json={}).status_code == 400


def test_health_and_metrics(client):
    assert client.get("/health").get_json()["model"]
    assert b"inference_latency_seconds" in client.get("/metrics").data
