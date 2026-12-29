"""Public Yahoo chart quotes used only when HKEX does not return a price."""

from __future__ import annotations

import logging
from typing import Any
from urllib.parse import quote

import httpx

from app.cache import TtlCache
from app.numbers import parse_number

log = logging.getLogger("option-terminal.yahoo")
_cache = TtlCache()
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)


def chart_quote(symbol: str) -> dict[str, Any] | None:
    cached = _cache.get(symbol)
    if cached is not None:
        return cached
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{quote(symbol)}?range=5d&interval=1d"
    try:
        with httpx.Client(timeout=15.0, follow_redirects=True, headers={"User-Agent": USER_AGENT}) as client:
            response = client.get(url)
            response.raise_for_status()
            payload = response.json()
    except Exception as exc:  # noqa: BLE001
        log.info("Yahoo chart %s failed: %s", symbol, exc)
        return None
    results = ((payload.get("chart") or {}).get("result") or [])
    if not results:
        return None
    meta = results[0].get("meta") or {}
    price = parse_number(meta.get("regularMarketPrice"))
    if price is None or price <= 0:
        return None
    previous = parse_number(meta.get("chartPreviousClose") or meta.get("previousClose"))
    change = price - previous if previous else None
    change_pct = (change / previous * 100.0) if change is not None and previous else None
    quote_payload = {
        "name": meta.get("longName") or meta.get("shortName") or symbol,
        "price": price,
        "previousClose": previous,
        "change": change,
        "changePct": change_pct,
        "open": parse_number(meta.get("regularMarketOpen")),
        "high": parse_number(meta.get("regularMarketDayHigh")),
        "low": parse_number(meta.get("regularMarketDayLow")),
        "volume": parse_number(meta.get("regularMarketVolume")),
        "currency": meta.get("currency") or "HKD",
        "asOf": None,
        "source": "Yahoo Finance",
    }
    return _cache.set(symbol, quote_payload, 20)
