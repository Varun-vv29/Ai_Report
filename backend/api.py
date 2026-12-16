"""Spec 03: FastAPI backend. Run: uvicorn api:app --reload --port 8000"""
import logging
import os
import threading

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

import config
import runner
import scores
import try_receipt
from marking import MARKING_RULES

log = logging.getLogger("ai-report-card")

state = {"running": False, "last_error": None}
_lock = threading.Lock()


def run_allowed() -> bool:
    """Run/Reset are off unless ALLOW_RUN=1, so visitors to the live demo can't wipe its results."""
    return os.environ.get("ALLOW_RUN") == "1"


def _require_run_allowed() -> None:
    if not run_allowed():
        raise HTTPException(status_code=403, detail="read-only demo: set ALLOW_RUN=1 to run or reset")


def try_allowed() -> bool:
    """Uploads ("Try your own") are off unless ALLOW_TRY=1: each one spends the Gemini key."""
    return os.environ.get("ALLOW_TRY") == "1"


class TryRequest(BaseModel):
    image: str
    answers: dict[str, str | None] = {}


def _run_in_background() -> None:
    try:
        runner.run_all(progress_callback=None)
    except Exception as exc:  # keep the server alive; surface the cause in /progress
        log.exception("run failed")
        state["last_error"] = str(exc)[:200]
    finally:
        with _lock:
            state["running"] = False


def create_app() -> FastAPI:
    app = FastAPI(title="AI Report Card", description="Two AIs. Same exam. Fair marking.")
    app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])
    runner.init_db()
    app.mount("/receipts", StaticFiles(directory=config.RECEIPTS_DIR), name="receipts")

    @app.post("/run")
    def run():
        _require_run_allowed()
        try:
            runner.require_api_key()
        except RuntimeError as exc:
            raise HTTPException(status_code=400, detail=str(exc))
        with _lock:
            if state["running"]:
                return {"started": False, "reason": "already running"}
            state["running"], state["last_error"] = True, None
        threading.Thread(target=_run_in_background, daemon=True).start()
        return {"started": True}

    @app.post("/reset")
    def reset():
        _require_run_allowed()
        with _lock:
            if state["running"]:
                raise HTTPException(status_code=409, detail="test is running")
            runner.reset()
        return {"reset": True}

    @app.get("/progress")
    def progress():
        out = {"running": state["running"], **runner.get_progress()}
        if state["last_error"]:
            out["last_error"] = state["last_error"]
        return out

    @app.get("/summary")
    def summary():
        return scores.get_summary()

    @app.get("/receipts-list")
    def receipts_list():
        return scores.list_receipts()

    @app.get("/receipt/{receipt_id}")
    def receipt(receipt_id: str):
        try:
            detail = scores.get_receipt(receipt_id)
        except KeyError:
            raise HTTPException(status_code=404, detail=f"no receipt {receipt_id}")
        return {**detail, "image_url": f"/receipts/{detail['file']}"}

    @app.get("/config")
    def get_config():
        return {"setups": config.SETUPS, "prompt": config.PROMPT, "marking_rules": MARKING_RULES,
                "repo_url": os.environ.get("REPO_URL", ""), "allow_run": run_allowed(),
                "allow_try": try_allowed()}

    @app.post("/try/{setup_id}")
    def try_receipt_endpoint(setup_id: str, body: TryRequest):
        if not try_allowed():
            raise HTTPException(status_code=403, detail="uploads are off: set ALLOW_TRY=1")
        setup = next((s for s in config.SETUPS if s["id"] == setup_id), None)
        if setup is None:
            raise HTTPException(status_code=404, detail=f"no setup {setup_id}")
        try:
            img_bytes = try_receipt.prepare_image(body.image)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc))
        try:
            truth = try_receipt.clean_answers(body.answers)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=f"Check the {exc} you typed")
        return try_receipt.read_receipt(setup, img_bytes, truth)

    @app.get("/export.csv")
    def export():
        return Response(scores.export_csv(), media_type="text/csv",
                        headers={"Content-Disposition": "attachment; filename=results.csv"})

    return app


app = create_app()
