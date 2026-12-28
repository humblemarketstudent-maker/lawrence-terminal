"""Assemble quotes and option chains for the eight Option Terminal names."""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any

from app import hkex, yahoo
from app.symbols import BOOK, Underlying, resolve

log = logging.getLogger("option-terminal")

OPTIONS_NOTE = (
    "Public HKEX delayed quotes. A blank last, bid, ask, volume, open interest, "
    "or implied volatility means that field was not on the exchange print. "
    "Nothing on this screen is filled in."
)
QUOTE_NOTE = "Quotes are public delayed prints from HKEX, with Yahoo Finance used only if HKEX has no price."
UNAVAILABLE_OPTIONS = (
    "Hong Kong options chain is unavailable for {name}. "
    "The public HKEX feed did not return expiries or strikes for this underlying."
)


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _quote_from_hkex(item: Underlying) -> dict[str, Any] | None:
    try:
        if item.kind == "index" and item.hkex_ric:
            row = hkex.index_quotes().get(item.hkex_ric)
            return dict(row) if row else None
        if item.hkex_code:
            return hkex.stock_quote(item.hkex_code)
    except Exception as exc:  # noqa: BLE001
        log.info("HKEX quote %s failed: %s", item.id, exc)
    return None


def quote_for(item: Underlying) -> dict[str, Any]:
    live = _quote_from_hkex(item)
    source_note = QUOTE_NOTE
    if live is None:
        live = yahoo.chart_quote(item.yahoo)
        if live is not None:
            source_note = "HKEX did not return a price. This quote is a public Yahoo Finance delayed print."
    if live is None or live.get("price") is None:
        return {
            "id": item.id,
            "display": item.display,
            "name": item.name,
            "kind": item.kind,
            "status": "unavailable",
            "price": None,
            "change": None,
            "changePct": None,
            "previousClose": None,
            "open": None,
            "high": None,
            "low": None,
            "volume": None,
            "currency": "HKD",
            "asOf": None,
            "source": None,
            "note": "No public quote was returned for this underlying.",
        }
    return {
        "id": item.id,
        "display": item.display,
        "name": live.get("name") or item.name,
        "kind": item.kind,
        "status": "ok",
        "price": live.get("price"),
        "change": live.get("change"),
        "changePct": live.get("changePct"),
        "previousClose": live.get("previousClose"),
        "open": live.get("open"),
        "high": live.get("high"),
        "low": live.get("low"),
        "volume": live.get("volume"),
        "currency": live.get("currency") or "HKD",
        "asOf": live.get("asOf"),
        "source": live.get("source"),
        "note": source_note,
    }


def options_for(item: Underlying, expiry_id: str | None = None) -> dict[str, Any]:
    try:
        expiries = hkex.option_expiries(item.ats)
    except Exception as exc:  # noqa: BLE001
        log.info("HKEX expiries %s failed: %s", item.ats, exc)
        expiries = []
    if not expiries:
        return {
            "available": False,
            "reason": UNAVAILABLE_OPTIONS.format(name=item.name),
            "expiries": [],
            "expiry": None,
            "rows": [],
            "asOf": None,
            "source": "HKEX",
            "delayed": True,
            "note": OPTIONS_NOTE,
        }
    chosen = next((row for row in expiries if row["id"] == expiry_id), None) or expiries[0]
    try:
        chain = hkex.option_chain(item.ats, chosen["id"])
    except Exception as exc:  # noqa: BLE001
        log.info("HKEX chain %s %s failed: %s", item.ats, chosen["id"], exc)
        return {
            "available": False,
            "reason": UNAVAILABLE_OPTIONS.format(name=item.name),
            "expiries": expiries,
            "expiry": chosen,
            "rows": [],
            "asOf": None,
            "source": "HKEX",
            "delayed": True,
            "note": OPTIONS_NOTE,
        }
    rows = chain.get("rows") or []
    if not rows:
        return {
            "available": False,
            "reason": UNAVAILABLE_OPTIONS.format(name=item.name),
            "expiries": expiries,
            "expiry": chosen,
            "rows": [],
            "asOf": chain.get("asOf"),
            "source": "HKEX",
            "delayed": True,
            "note": OPTIONS_NOTE,
        }
    return {
        "available": True,
        "reason": None,
        "expiries": expiries,
        "expiry": chosen,
        "rows": rows,
        "asOf": chain.get("asOf"),
        "source": "HKEX",
        "delayed": True,
        "atmHint": None,
        "note": OPTIONS_NOTE,
    }


def book() -> dict[str, Any]:
    rows = []
    for item in BOOK:
        quote = quote_for(item)
        rows.append(
            {
                "id": item.id,
                "display": item.display,
                "name": item.name,
                "shortName": item.short_name,
                "kind": item.kind,
                "ats": item.ats,
                "quote": quote,
            }
        )
    return {"name": "Option Terminal", "underlyings": rows, "asOf": _now()}


def desk(raw: str, expiry_id: str | None = None) -> dict[str, Any] | None:
    item = resolve(raw)
    if item is None:
        return None
    quote = quote_for(item)
    options = options_for(item, expiry_id)
    if quote.get("price") is not None:
        options["atmHint"] = quote["price"]
    return {
        "underlying": {
            "id": item.id,
            "display": item.display,
            "name": item.name,
            "shortName": item.short_name,
            "kind": item.kind,
            "ats": item.ats,
        },
        "quote": quote,
        "options": options,
        "asOf": _now(),
    }
