"""Option Terminal HTTP API and production static host."""

from __future__ import annotations

import json
import logging
import os
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from app import ibkr, ibkr_config
from app.service import board, book, desk, panel_events, underlying_view
from app.symbols import resolve

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("option-terminal")


def _frontend_dist() -> Path | None:
    candidates: list[Path] = []
    env = os.getenv("FRONTEND_DIST")
    if env:
        candidates.append(Path(env))
    here = Path(__file__).resolve()
    if len(here.parents) >= 3:
        candidates.append(here.parents[2] / "frontend" / "dist")
    if len(here.parents) >= 2:
        candidates.append(here.parents[1] / "frontend" / "dist")
        candidates.append(here.parents[1] / "static")
    seen: set[Path] = set()
    for path in candidates:
        try:
            resolved = path.resolve()
        except OSError:
            continue
        if resolved in seen:
            continue
        seen.add(resolved)
        if (resolved / "index.html").is_file():
            return resolved
    return None


FRONTEND_DIST = _frontend_dist()

app = FastAPI(title="Option Terminal", version="1.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


class IbkrConfigIn(BaseModel):
    transport: str = Field(default="tws")
    host: str = Field(default="127.0.0.1")
    port: int = Field(default=7497)
    clientId: int | None = None
    scheme: str | None = None


@app.exception_handler(Exception)
async def unhandled(_request, exc: Exception):
    if isinstance(exc, HTTPException):
        raise exc
    log.exception("unhandled error")
    return JSONResponse(
        status_code=500,
        content={"error": "internal", "detail": "Option Terminal hit an unexpected error."},
    )


def _health() -> dict:
    link = ibkr.status()
    return {
        "ok": True,
        "service": "option-terminal",
        "name": "Option Terminal",
        "health": "/api/health",
        "ibkr": {
            "connected": bool(link.get("connected")),
            "transport": link.get("transport"),
            "host": link.get("host"),
            "port": link.get("port"),
            "detail": link.get("detail"),
            "marketDataStatus": link.get("marketDataStatus"),
        },
    }


@app.get("/health")
@app.get("/api/health")
def health():
    return _health()


@app.get("/api/ibkr/status")
def api_ibkr_status():
    return ibkr.status(force=True)


@app.get("/api/ibkr/config")
def api_ibkr_config():
    return ibkr_config.current().as_dict()


@app.post("/api/ibkr/config")
def api_ibkr_config_update(body: IbkrConfigIn):
    try:
        cfg = ibkr_config.update(body.model_dump())
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    ibkr.reset_status()
    return {"config": cfg.as_dict(), "status": ibkr.status(force=True)}


@app.get("/api/book")
def api_book():
    return book()


@app.get("/api/board")
def api_board(expiries: str | None = None):
    chosen: dict[str, str] = {}
    if expiries:
        for part in expiries.split(","):
            if ":" not in part:
                continue
            key, value = part.split(":", 1)
            if key and value:
                chosen[key] = value
    return board(chosen)


@app.get("/api/resolve")
def api_resolve(q: str = Query("", min_length=0)):
    item = resolve(q)
    if item is None:
        raise HTTPException(status_code=404, detail="That code is not one of the eight Option Terminal underlyings.")
    return {
        "id": item.id,
        "display": item.display,
        "name": item.name,
        "kind": item.kind,
        "conid": item.conid,
        "exchange": item.ib_exchange,
    }


@app.get("/api/desk/{symbol:path}")
def api_desk(symbol: str, expiry: str | None = None):
    payload = desk(symbol, expiry)
    if payload is None:
        raise HTTPException(status_code=404, detail="That code is not one of the eight Option Terminal underlyings.")
    return payload


@app.get("/api/panel/{symbol}/events")
def api_panel_events(symbol: str, expiry: str | None = None):
    item = resolve(symbol)
    if item is None:
        raise HTTPException(status_code=404, detail="That code is not one of the eight Option Terminal underlyings.")

    def generate():
        for event in panel_events(item, expiry):
            yield json.dumps(event) + "\n"

    return StreamingResponse(generate(), media_type="application/x-ndjson")


@app.get("/api/panel/{symbol:path}")
def api_panel(symbol: str, expiry: str | None = None):
    payload = desk(symbol, expiry)
    if payload is None:
        raise HTTPException(status_code=404, detail="That code is not one of the eight Option Terminal underlyings.")
    return payload


@app.get("/api/underlying/{symbol:path}")
def api_underlying(symbol: str):
    payload = underlying_view(symbol)
    if payload is None:
        raise HTTPException(status_code=404, detail="That code is not one of the eight Option Terminal underlyings.")
    return payload


@app.get("/")
def root():
    if FRONTEND_DIST:
        return FileResponse(FRONTEND_DIST / "index.html")
    return {"service": "option-terminal", "name": "Option Terminal", "health": "/api/health"}


if FRONTEND_DIST:
    assets = FRONTEND_DIST / "assets"
    if assets.is_dir():
        app.mount("/assets", StaticFiles(directory=assets), name="assets")

    @app.get("/{path:path}")
    def spa(path: str):
        if path.startswith("api/") or path == "health":
            raise HTTPException(status_code=404, detail="Not found")
        target = FRONTEND_DIST / path
        if target.is_file():
            return FileResponse(target)
        return FileResponse(FRONTEND_DIST / "index.html")
