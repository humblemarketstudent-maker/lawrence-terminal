"""Option Terminal HTTP API and production static host."""

from __future__ import annotations

import logging
import os
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app.service import book, desk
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

app = FastAPI(title="Option Terminal", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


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
    return {
        "ok": True,
        "service": "option-terminal",
        "name": "Option Terminal",
        "health": "/api/health",
    }


@app.get("/health")
@app.get("/api/health")
def health():
    return _health()


@app.get("/api/book")
def api_book():
    return book()


@app.get("/api/resolve")
def api_resolve(q: str = Query("", min_length=0)):
    item = resolve(q)
    if item is None:
        raise HTTPException(status_code=404, detail="That code is not one of the eight Option Terminal underlyings.")
    return {"id": item.id, "display": item.display, "name": item.name, "kind": item.kind}


@app.get("/api/desk/{symbol:path}")
def api_desk(symbol: str, expiry: str | None = None):
    payload = desk(symbol, expiry)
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
