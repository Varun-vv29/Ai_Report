import threading
import time

import pytest
from fastapi.testclient import TestClient

import api
import runner


@pytest.fixture
def client(tmp_data):
    api.state["running"] = False
    return TestClient(api.create_app())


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
