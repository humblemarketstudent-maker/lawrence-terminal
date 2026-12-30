"""Assemble IBKR option panels and public underlying research."""

from __future__ import annotations

import logging
from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import TimeoutError as FuturesTimeout
from datetime import datetime, timezone
from typing import Any

from app import hkex, ibkr, research, shortsell
from app.symbols import BOOK, Underlying, resolve

log = logging.getLogger("option-terminal")

OPTIONS_NOTE = (
    "Option bid, ask, last, volume, open interest, and implied volatility come from the IBKR session. "
    "A blank field means IBKR did not print that value. Nothing on this screen is filled in, "
    "and delayed HKEX option quotes are not used."
)
DISCONNECTED_OPTIONS = (
    "Trader Workstation is not connected. This chain is blank. Log in to Trader Workstation, then refresh."
)


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _blank_options(item: Underlying, reason: str, expiries: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    return {
        "available": False,
        "reason": reason,
        "expiries": expiries or [],
        "expiry": None,
        "rows": [],
        "asOf": None,
        "source": None,
        "delayed": False,
        "atmHint": None,
        "note": OPTIONS_NOTE,
    }


def _public_expiry(row: dict[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in row.items() if key != "strikes"}


def options_for(item: Underlying, expiry_id: str | None = None) -> dict[str, Any]:
    link = ibkr.status()
    if not link.get("connected"):
        return _blank_options(item, link.get("detail") or DISCONNECTED_OPTIONS)
    expiries = [_public_expiry(row) for row in ibkr.expiries_for(item)]
    if not expiries:
        return _blank_options(
            item,
            f"IBKR is connected, but it did not return option expiries for {item.name}.",
        )
    chosen = next((row for row in expiries if row["id"] == expiry_id), None) or expiries[0]
    chain = ibkr.chain_for(item, chosen["id"])
    return _options_from_chain(item, expiries, chosen, chain)


def _options_from_chain(
    item: Underlying,
    expiries: list[dict[str, Any]],
    chosen: dict[str, Any],
    chain: dict[str, Any],
) -> dict[str, Any]:
    rows = chain.get("rows") or []
    note = OPTIONS_NOTE
    if chain.get("strikeWindow") and chain.get("spot") is not None:
        note = (
            f"{OPTIONS_NOTE} Strikes shown are within 10% of the IBKR underlying price "
            f"{chain['spot']}."
        )
    if not rows:
        reason = f"IBKR did not return strikes for the {chosen.get('label') or chosen['id']} expiry of {item.name}."
        if chain.get("strikeWindow"):
            reason = (
                f"IBKR did not return strikes within 10% of the underlying price "
                f"for the {chosen.get('label') or chosen['id']} expiry of {item.name}."
            )
        payload = _blank_options(item, reason, expiries)
        payload["expiry"] = chosen
        payload["note"] = note
        return payload
    return {
        "available": True,
        "reason": None if chain.get("complete", True) else "Waiting for IBKR quotes.",
        "expiries": expiries,
        "expiry": chosen,
        "rows": rows,
        "asOf": chain.get("asOf"),
        "source": "IBKR",
        "delayed": False,
        "atmHint": None,
        "note": note,
    }


def panel(item: Underlying, expiry_id: str | None = None) -> dict[str, Any]:
    try:
        quote = ibkr.quote_for(item, fresh=True)
        options = options_for(item, expiry_id)
    except Exception as exc:  # noqa: BLE001
        log.info("Panel %s failed: %s", item.id, exc)
        quote = ibkr.disconnected_quote(item, "Trader Workstation is not connected. Option quotes are blank.")
        options = _blank_options(item, "Trader Workstation is not connected. Option quotes are blank.")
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
            "conid": item.conid,
            "exchange": item.ib_exchange,
            "ibSymbol": item.ib_symbol,
        },
        "quote": quote,
        "options": options,
        "asOf": _now(),
    }


def board(expiries: dict[str, str] | None = None) -> dict[str, Any]:
    chosen = expiries or {}
    try:
        ibkr.prefetch_book_quotes()
    except Exception as exc:  # noqa: BLE001
        log.info("Book quote prefetch failed: %s", exc)
    panels = [panel(item, chosen.get(item.id)) for item in BOOK]
    try:
        link = dict(ibkr.status())
    except Exception as exc:  # noqa: BLE001
        log.info("Board status failed: %s", exc)
        link = {
            "connected": False,
            "transport": "tws",
            "host": "127.0.0.1",
            "port": 7497,
            "label": "TWS paper 127.0.0.1:7497",
            "detail": "Trader Workstation is not connected. Option quotes are blank.",
            "marketDataStatus": None,
        }
    names = [row["quote"].get("marketDataStatus") for row in panels if row["quote"].get("marketDataStatus")]
    if names:
        if any(name != "REALTIME" for name in names):
            link["marketDataStatus"] = next(name for name in names if name != "REALTIME")
        else:
            link["marketDataStatus"] = "REALTIME"
        if link.get("connected") and link.get("marketDataStatus"):
            status_name = link["marketDataStatus"]
            detail = str(link.get("detail") or "IBKR connected.")
            if f"IBKR data status {status_name}" not in detail:
                detail = f"{detail} IBKR data status {status_name}."
            if status_name != "REALTIME" and "not labeled live" not in detail:
                detail = f"{detail} This is not labeled live."
            link["detail"] = detail
    return {
        "name": "Option Terminal",
        "ibkr": link,
        "panels": panels,
        "asOf": _now(),
    }


def book() -> dict[str, Any]:
    rows = []
    for item in BOOK:
        quote = ibkr.quote_for(item)
        rows.append(
            {
                "id": item.id,
                "display": item.display,
                "name": item.name,
                "shortName": item.short_name,
                "kind": item.kind,
                "ats": item.ats,
                "conid": item.conid,
                "quote": quote,
            }
        )
    return {"name": "Option Terminal", "ibkr": ibkr.status(), "underlyings": rows, "asOf": _now()}


def _cash_turnover(item: Underlying) -> tuple[float | None, float | None, str | None]:
    if not item.hkex_code:
        return None, None, None
    try:
        quote = hkex.stock_quote(item.hkex_code)
    except Exception as exc:  # noqa: BLE001
        log.info("HKEX turnover %s failed: %s", item.id, exc)
        return None, None, None
    if not quote:
        return None, None, None
    return quote.get("turnover"), quote.get("volume"), quote.get("asOf")


def _shortsell_or_skip(
    code: str,
    turnover: float | None,
    volume: float | None,
    turnover_as_of: str | None,
) -> dict[str, Any]:
    try:
        with ThreadPoolExecutor(max_workers=1) as pool:
            shorts = pool.submit(shortsell.for_stock, code, turnover, volume, turnover_as_of).result(timeout=12)
        if shorts.get("cashTurnover") is not None:
            shorts["cashTurnover"]["asOf"] = turnover_as_of
        return shorts
    except (FuturesTimeout, Exception) as exc:  # noqa: BLE001
        log.info("Short-sell skipped for %s: %s", code, exc)
        return shortsell.skipped("Short-sell reports were skipped because they did not load in time.")


def underlying_view(raw: str) -> dict[str, Any] | None:
    item = resolve(raw)
    if item is None:
        return None
    chart = research.chart_bars(item.yahoo)
    news = research.news_for(item.yahoo)
    funds = research.fundamentals(item)
    profile = funds.get("profile") if isinstance(funds.get("profile"), dict) else {}
    info = research.info_for(item, chart.get("meta") or {}, profile)
    bars = chart.get("bars") or []
    recent = list(reversed(bars[-10:]))
    turnover, volume, turnover_as_of = _cash_turnover(item)
    if item.kind == "stock" and item.hkex_code:
        shorts = _shortsell_or_skip(item.hkex_code, turnover, volume, turnover_as_of)
    else:
        shorts = shortsell.not_applicable()
    quote = ibkr.quote_for(item)
    return {
        "underlying": {
            "id": item.id,
            "display": item.display,
            "name": item.name,
            "shortName": item.short_name,
            "kind": item.kind,
            "conid": item.conid,
            "exchange": item.ib_exchange,
        },
        "ibkr": ibkr.status(),
        "quote": quote,
        "chart": chart,
        "news": news,
        "info": info,
        "recentTrading": {
            "bars": recent,
            "source": chart.get("source"),
            "note": "Recent trading shows public daily bars with their dates. These are not IBKR live prints.",
        },
        "fundamentals": funds,
        "shortSell": shorts,
        "asOf": _now(),
    }


def desk(raw: str, expiry_id: str | None = None) -> dict[str, Any] | None:
    item = resolve(raw)
    if item is None:
        return None
    payload = panel(item, expiry_id)
    payload["ibkr"] = ibkr.status()
    return payload


def panel_events(item: Underlying, expiry_id: str | None = None):
    """Yield the selected chain as IBKR answers, without inventing prices."""
    try:
        link = ibkr.status()
        quote = ibkr.quote_for(item, fresh=True)
        payload = _panel_payload(item, quote, _blank_options(item, "Waiting for IBKR quotes."))
        payload["ibkr"] = link
        payload["stage"] = "quote"
        yield payload
        if not link.get("connected"):
            blank = panel(item, expiry_id)
            blank["ibkr"] = link
            blank["stage"] = "done"
            yield blank
            return
        expiries = [_public_expiry(row) for row in ibkr.expiries_for(item)]
        if not expiries:
            options = _blank_options(
                item,
                f"IBKR is connected, but it did not return option expiries for {item.name}.",
            )
            payload = _panel_payload(item, quote, options)
            payload["ibkr"] = ibkr.status()
            payload["stage"] = "done"
            yield payload
            return
        chosen = next((row for row in expiries if row["id"] == expiry_id), None) or expiries[0]
        last_options = _blank_options(item, "Waiting for IBKR quotes.", expiries)
        last_options["expiry"] = chosen
        payload = _panel_payload(item, quote, last_options)
        for chain in ibkr.chain_updates(item, chosen["id"]):
            last_options = _options_from_chain(item, expiries, chosen, chain)
            if quote.get("price") is not None:
                last_options["atmHint"] = quote["price"]
            payload = _panel_payload(item, quote, last_options)
            payload["ibkr"] = ibkr.status()
            payload["stage"] = "done" if chain.get("complete") else "quotes"
            yield payload
        if payload.get("stage") != "done":
            payload["stage"] = "done"
            yield payload
    except Exception as exc:  # noqa: BLE001
        log.info("Panel stream %s failed: %s", item.id, exc)
        quote = ibkr.disconnected_quote(item, "Trader Workstation is not connected. Option quotes are blank.")
        options = _blank_options(item, "Trader Workstation is not connected. Option quotes are blank.")
        payload = _panel_payload(item, quote, options)
        payload["ibkr"] = ibkr.status()
        payload["stage"] = "done"
        yield payload


def _panel_payload(item: Underlying, quote: dict[str, Any], options: dict[str, Any]) -> dict[str, Any]:
    return {
        "underlying": {
            "id": item.id,
            "display": item.display,
            "name": item.name,
            "shortName": item.short_name,
            "kind": item.kind,
            "ats": item.ats,
            "conid": item.conid,
            "exchange": item.ib_exchange,
            "ibSymbol": item.ib_symbol,
        },
        "quote": quote,
        "options": options,
        "asOf": _now(),
    }
