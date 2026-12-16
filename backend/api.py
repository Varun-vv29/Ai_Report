"""Spec 03: FastAPI backend. Run: uvicorn api:app --reload --port 8000"""
import logging
import os
import threading

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from fastapi.staticfiles import StaticFiles

import config
import runner
import scores
from marking import MARKING_RULES

log = logging.getLogger("ai-report-card")

state = {"running": False, "last_error": None}
_lock = threading.Lock()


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
        with _lock:
            if state["running"]:
                return {"started": False, "reason": "already running"}
            state["running"], state["last_error"] = True, None
        threading.Thread(target=_run_in_background, daemon=True).start()
        return {"started": True}

    @app.post("/reset")
    def reset():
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
                "repo_url": os.environ.get("REPO_URL", "")}

    @app.get("/export.csv")
    def export():
        return Response(scores.export_csv(), media_type="text/csv",
                        headers={"Content-Disposition": "attachment; filename=results.csv"})

    return app


app = create_app()
