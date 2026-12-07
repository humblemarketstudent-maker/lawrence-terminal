"""Yahoo Finance futures quotes for the CMD strip.

Symbols below were checked against the public chart on 2026-12-07.
CL=F, BZ=F, GC=F, and HG=F came back as FUTURE with a same-week print.
Iron ore is not listed: Yahoo search returned equities and ETFs only, and
TIO=F was an alt symbol whose last trade was in 2021.
"""

from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timezone
from urllib.parse import quote

import httpx

from app.schemas import CommodityBoard, CommodityRow
from app.services.yahoo_public import session_change
from app.util import num

log = logging.getLogger(__name__)

UA = "APEX Terminal research@apex-terminal.local"
NOTE = (
    "Yahoo Finance futures. These are exchange futures, not cash indexes. "
    "Iron ore is omitted: a Yahoo search on 2026-12-07 returned no live iron-ore future. "
    "TIO=F last traded in 2021 and was not a future quote, so it is not shown. "
    "Change uses the prior daily close when the chart has it, otherwise Yahoo fulldayChange. "
    "Quote units (barrel, ounce, pound) are not in the chart payload and are not filled in."
)

# Desk name, Yahoo symbol. Order is the strip order.
CONTRACTS: tuple[tuple[str, str], ...] = (
    ("WTI", "CL=F"),
    ("Brent", "BZ=F"),
    ("Gold", "GC=F"),
    ("Copper", "HG=F"),
)

_MAX_AGE_DAYS = 5.0


def _blank(name: str, symbol: str, reason: str) -> CommodityRow:
    return CommodityRow(name=name, symbol=symbol, status="unavailable", reason=reason)


def commodity_from_chart(
    name: str,
    symbol: str,
    result: dict | None,
    *,
    now: datetime | None = None,
) -> CommodityRow:
    """Map one Yahoo v8 chart result. A missing or stale print stays blank."""
    if not result:
        return _blank(name, symbol, "Yahoo chart did not return a quote.")
    meta = result.get("meta") or {}
    instrument = str(meta.get("instrumentType") or "").upper()
    if instrument != "FUTURE":
        return _blank(name, symbol, f"Yahoo instrument type is {instrument or 'blank'}, not FUTURE.")
    price = num(meta.get("regularMarketPrice"))
    if price is None or price <= 0:
        return _blank(name, symbol, "Yahoo chart had no last price.")
    moment = now or datetime.now(timezone.utc)
    traded = num(meta.get("regularMarketTime"))
    if traded is None:
        return _blank(name, symbol, "Yahoo chart had no last-trade time.")
    age_days = (moment.timestamp() - traded) / 86400.0
    if age_days > _MAX_AGE_DAYS:
        return _blank(name, symbol, "Last trade is more than five days old.")
    block = ((result.get("indicators") or {}).get("quote") or [{}])[0]
    closes = [value for value in (num(item) for item in (block.get("close") or [])) if value is not None and value > 0]
    previous, change = session_change(price, closes, num(meta.get("fulldayChange")))
    change_pct = change / previous * 100.0 if change is not None and previous else None
    contract = meta.get("shortName") or meta.get("longName")
    venue = meta.get("fullExchangeName") or meta.get("exchangeName")
    currency = meta.get("currency") if isinstance(meta.get("currency"), str) else None
    volume = num(meta.get("regularMarketVolume"))
    return CommodityRow(
        name=name,
        symbol=symbol,
        contract=str(contract) if contract else None,
        venue=str(venue) if venue else None,
        currency=currency,
        price=price,
        change=change,
        changePct=change_pct,
        previousClose=previous,
        dayHigh=num(meta.get("regularMarketDayHigh")),
        dayLow=num(meta.get("regularMarketDayLow")),
        volume=volume if volume and volume > 0 else None,
        status="ok",
        source="Yahoo Finance chart",
    )


def empty_commodities(reason: str) -> CommodityBoard:
    return CommodityBoard(
        rows=[_blank(name, symbol, reason) for name, symbol in CONTRACTS],
        note=NOTE,
    )


async def _one_chart(client: httpx.AsyncClient, symbol: str) -> dict | None:
    try:
        response = await client.get(
            "https://query1.finance.yahoo.com/v8/finance/chart/" + quote(symbol, safe=""),
            params={"range": "10d", "interval": "1d", "includePrePost": "false"},
        )
        response.raise_for_status()
        payload = response.json()
    except Exception as exc:
        log.info("commodity chart %s: %s", symbol, exc)
        return None
    result = ((payload.get("chart") or {}).get("result") or [None])[0]
    return result if isinstance(result, dict) else None


async def fetch_commodities() -> CommodityBoard:
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
        )
    }
    timeout = httpx.Timeout(12.0, connect=4.0)
    async with httpx.AsyncClient(timeout=timeout, follow_redirects=True, headers=headers) as client:
        results = await asyncio.gather(*(_one_chart(client, symbol) for _, symbol in CONTRACTS))
    rows = [
        commodity_from_chart(name, symbol, result)
        for (name, symbol), result in zip(CONTRACTS, results, strict=True)
    ]
    return CommodityBoard(rows=rows, note=NOTE)
