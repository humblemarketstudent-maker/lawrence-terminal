"""Assemble quotes and option chains for the eight Option Terminal names."""

from __future__ import annotations

import calendar
import logging
from datetime import date, datetime, timezone
from typing import Any

from app import hkex, yahoo
from app.symbols import BOOK, Underlying, resolve

log = logging.getLogger("option-terminal")

OPTIONS_NOTE = (
    "Public HKEX delayed quotes, including weekly expiries when HKEX lists them. "
    "A blank last, bid, ask, volume, open interest, or implied volatility means "
    "that field was not on the exchange print. Nothing on this screen is filled in."
)
QUOTE_NOTE = "Quotes are public delayed prints from HKEX, with Yahoo Finance used only if HKEX has no price."
UNAVAILABLE_OPTIONS = (
    "Hong Kong options chain is unavailable for {name}. "
    "The public HKEX feed did not return expiries or strikes for this underlying."
)
UNAVAILABLE_WEEKLY_CHAIN = (
    "The public HKEX feed did not return a chain for the {label} weekly expiry of {name}."
)
WEEKLY_LIST_MISS = "Weekly expiries could not be loaded from the public HKEX feed."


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


def _monthly_sort_date(expiry_id: str) -> date:
    if len(expiry_id) == 6 and expiry_id.isdigit():
        month = int(expiry_id[:2])
        year = int(expiry_id[2:])
        if 1 <= month <= 12:
            last = calendar.monthrange(year, month)[1]
            return date(year, month, last)
    return date.max


def _weekly_sort_date(expiry_id: str) -> date:
    if len(expiry_id) == 8 and expiry_id.isdigit():
        day = int(expiry_id[:2])
        month = int(expiry_id[2:4])
        year = int(expiry_id[4:])
        try:
            return date(year, month, day)
        except ValueError:
            return date.max
    return date.max


def _weekly_label(raw: str) -> str:
    text = (raw or "").strip()
    if not text:
        return "Weekly"
    if text.upper().endswith(" W") or "WEEKLY" in text.upper():
        return text
    return f"{text} W"


def merge_expiries(
    monthly: list[dict[str, str]],
    weekly: list[dict[str, str]],
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    seen: set[str] = set()
    for item in monthly:
        expiry_id = str(item.get("id") or "").strip()
        if not expiry_id or expiry_id in seen:
            continue
        seen.add(expiry_id)
        rows.append(
            {
                "id": expiry_id,
                "label": str(item.get("label") or expiry_id).strip(),
                "kind": "monthly",
                "sortDate": _monthly_sort_date(expiry_id).isoformat(),
            }
        )
    for item in weekly:
        expiry_id = str(item.get("id") or "").strip()
        if not expiry_id or expiry_id in seen:
            continue
        seen.add(expiry_id)
        raw_label = str(item.get("label") or expiry_id).strip()
        rows.append(
            {
                "id": expiry_id,
                "label": _weekly_label(raw_label),
                "kind": "weekly",
                "sortDate": _weekly_sort_date(expiry_id).isoformat(),
            }
        )
    rows.sort(key=lambda row: (row["sortDate"], 0 if row["kind"] == "monthly" else 1, row["id"]))
    for row in rows:
        row.pop("sortDate", None)
    return rows


def _chain_ats(item: Underlying, expiry: dict[str, Any]) -> str:
    if expiry.get("kind") == "weekly":
        return f"{item.ats}W"
    return item.ats


def _unavailable_reason(item: Underlying, expiry: dict[str, Any] | None) -> str:
    if expiry and expiry.get("kind") == "weekly":
        return UNAVAILABLE_WEEKLY_CHAIN.format(label=expiry.get("label") or expiry.get("id"), name=item.name)
    return UNAVAILABLE_OPTIONS.format(name=item.name)


def _options_payload(
    *,
    available: bool,
    reason: str | None,
    expiries: list[dict[str, Any]],
    expiry: dict[str, Any] | None,
    rows: list[dict[str, Any]],
    as_of: str | None,
    note: str,
) -> dict[str, Any]:
    return {
        "available": available,
        "reason": reason,
        "expiries": expiries,
        "expiry": expiry,
        "rows": rows,
        "asOf": as_of,
        "source": "HKEX",
        "delayed": True,
        "atmHint": None,
        "note": note,
    }


def options_for(item: Underlying, expiry_id: str | None = None) -> dict[str, Any]:
    monthly: list[dict[str, str]] = []
    weekly: list[dict[str, str]] = []
    weekly_failed = False
    try:
        monthly = hkex.option_expiries(item.ats)
    except Exception as exc:  # noqa: BLE001
        log.info("HKEX expiries %s failed: %s", item.ats, exc)
        monthly = []
    try:
        weekly = hkex.weekly_option_expiries(item.ats)
    except Exception as exc:  # noqa: BLE001
        log.info("HKEX weekly expiries %s failed: %s", item.ats, exc)
        weekly = []
        weekly_failed = True
    expiries = merge_expiries(monthly, weekly)
    note = OPTIONS_NOTE if not weekly_failed else f"{OPTIONS_NOTE} {WEEKLY_LIST_MISS}"
    if not expiries:
        return _options_payload(
            available=False,
            reason=UNAVAILABLE_OPTIONS.format(name=item.name),
            expiries=[],
            expiry=None,
            rows=[],
            as_of=None,
            note=note,
        )
    chosen = next((row for row in expiries if row["id"] == expiry_id), None) or expiries[0]
    chain_ats = _chain_ats(item, chosen)
    try:
        chain = hkex.option_chain(chain_ats, chosen["id"])
    except Exception as exc:  # noqa: BLE001
        log.info("HKEX chain %s %s failed: %s", chain_ats, chosen["id"], exc)
        return _options_payload(
            available=False,
            reason=_unavailable_reason(item, chosen),
            expiries=expiries,
            expiry=chosen,
            rows=[],
            as_of=None,
            note=note,
        )
    rows = chain.get("rows") or []
    if not rows:
        return _options_payload(
            available=False,
            reason=_unavailable_reason(item, chosen),
            expiries=expiries,
            expiry=chosen,
            rows=[],
            as_of=chain.get("asOf"),
            note=note,
        )
    return _options_payload(
        available=True,
        reason=None,
        expiries=expiries,
        expiry=chosen,
        rows=rows,
        as_of=chain.get("asOf"),
        note=note,
    )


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
