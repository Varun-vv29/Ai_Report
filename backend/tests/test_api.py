import base64
import io
import threading
import time

import pytest
from fastapi.testclient import TestClient
from PIL import Image

import api
import runner


@pytest.fixture
def client(tmp_data, monkeypatch):
    monkeypatch.setenv("ALLOW_RUN", "1")
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    api.state["running"] = False
    return TestClient(api.create_app())


@pytest.fixture
def read_only_client(tmp_data, monkeypatch):
    monkeypatch.delenv("ALLOW_RUN", raising=False)
    api.state["running"] = False
    return TestClient(api.create_app())


def test_run_and_reset_refused_when_read_only(read_only_client, monkeypatch):
    called = []
    monkeypatch.setattr(runner, "run_all", lambda progress_callback=None: called.append(1))
    assert read_only_client.post("/run").status_code == 403
    assert read_only_client.post("/reset").status_code == 403
    assert called == []
    assert read_only_client.get("/config").json()["allow_run"] is False
    assert read_only_client.get("/summary").status_code == 200


def test_config_reports_allow_run_when_enabled(client):
    assert client.get("/config").json()["allow_run"] is True


def _tiny_png() -> str:
    buf = io.BytesIO()
    Image.new("RGB", (4, 4), "white").save(buf, "PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


TINY_PNG = _tiny_png()
TRY_ANSWER = '{"shop": "A1 Medicals", "date": "05/12/2026", "tax": "54", "total": "1,134"}'


@pytest.fixture
def try_client(client, monkeypatch):
    monkeypatch.setenv("ALLOW_TRY", "1")
    return client


def test_try_refused_unless_allow_try(client, monkeypatch):
    monkeypatch.delenv("ALLOW_TRY", raising=False)
    assert client.post("/try/lite", json={"image": TINY_PNG}).status_code == 403
    assert client.get("/config").json()["allow_try"] is False


def test_try_reads_with_fake_model_and_saves_nothing(try_client, monkeypatch):
    monkeypatch.setattr(runner, "call_gemini", lambda model, img: TRY_ANSWER)
    assert try_client.get("/config").json()["allow_try"] is True
    res = try_client.post("/try/lite", json={"image": TINY_PNG, "answers": {"total": "1134", "date": ""}})
    assert res.status_code == 200
    body = res.json()
    assert body["setup"] == "lite" and body["status"] == "ok"
    assert body["marks"]["total"]["correct"] is True and body["marks"]["date"] is None
    assert try_client.get("/progress").json()["lite"]["done"] == 0


def test_try_unknown_setup_404(try_client):
    assert try_client.post("/try/nope", json={"image": TINY_PNG}).status_code == 404


def test_try_bad_image_or_answer_400(try_client):
    bad_img = try_client.post("/try/lite", json={"image": "aGVsbG8="})
    assert bad_img.status_code == 400 and "not an image" in bad_img.json()["detail"]
    bad_answer = try_client.post("/try/lite", json={"image": TINY_PNG, "answers": {"date": "soon"}})
    assert bad_answer.status_code == 400 and "date" in bad_answer.json()["detail"]


def test_summary_and_list_on_empty_db(client):
    s = client.get("/summary")
    assert s.status_code == 200 and s.json()["recommendation"]["pick"] is None
    items = client.get("/receipts-list").json()
    assert len(items) == 3 and all(i["flash_ok"] is None for i in items)


def test_run_twice_is_refused_and_reset_blocked_while_running(client, monkeypatch):
    release = threading.Event()
    monkeypatch.setattr(runner, "run_all", lambda progress_callback=None: release.wait(5))
    assert client.post("/run").json() == {"started": True}
    assert client.post("/run").json() == {"started": False, "reason": "already running"}
    assert client.get("/progress").json()["running"] is True
    assert client.post("/reset").status_code == 409
    release.set()
    for _ in range(50):
        if not client.get("/progress").json()["running"]:
            break
        time.sleep(0.05)
    assert client.post("/reset").json() == {"reset": True}


def test_progress_shape(client):
    p = client.get("/progress").json()
    assert p == {"running": False, "flash": {"done": 0, "total": 3}, "lite": {"done": 0, "total": 3}}


def test_receipt_detail_and_404(client):
    r = client.get("/receipt/r01").json()
    assert r["image_url"] == "/receipts/r01.png" and r["truth"]["shop"] == "A1 Medicals"
    img = client.get(r["image_url"])
    assert img.status_code == 200 and img.headers["content-type"] == "image/png"
    assert client.get("/receipt/r99").status_code == 404


def test_config_exposes_prompt_and_rules(client):
    c = client.get("/config").json()
    assert "You are reading a photo of a shop receipt." in c["prompt"]
    assert [s["id"] for s in c["setups"]] == ["flash", "lite"]
    assert len(c["marking_rules"]) >= 3 and "repo_url" in c


def test_export_csv_headers(client):
    r = client.get("/export.csv")
    assert r.headers["content-type"].startswith("text/csv")
    assert "attachment" in r.headers["content-disposition"]
    assert r.text.startswith("receipt_id,setup")


def test_cors_allows_any_origin(client):
    r = client.get("/summary", headers={"Origin": "https://example.vercel.app"})
    assert r.headers["access-control-allow-origin"] == "*"


def test_run_refused_without_api_key(client, monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY")
    called = []
    monkeypatch.setattr(runner, "run_all", lambda progress_callback=None: called.append(1))
    response = client.post("/run")
    assert response.status_code == 400 and "backend/.env" in response.json()["detail"]
    assert called == [] and client.get("/progress").json()["running"] is False
