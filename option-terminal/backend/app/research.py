"""Public chart, news, profile, and fundamentals. These are not IBKR option quotes."""

from __future__ import annotations

import logging
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from typing import Any
from urllib.parse import quote

import httpx

from app.cache import TtlCache
from app.numbers import parse_number
from app.symbols import Underlying

log = logging.getLogger("option-terminal.research")
_cache = TtlCache()
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)

_yahoo_cookie: dict[str, Any] = {"crumb": None, "cookies": None, "fetched": 0.0}


def _client() -> httpx.Client:
    return httpx.Client(timeout=20.0, follow_redirects=True, headers={"User-Agent": USER_AGENT})


def chart_bars(symbol: str, range_: str = "3mo", interval: str = "1d") -> dict[str, Any]:
    key = f"chart:{symbol}:{range_}:{interval}"
    cached = _cache.get(key)
    if cached is not None:
        return cached
    url = (
        f"https://query1.finance.yahoo.com/v8/finance/chart/{quote(symbol)}"
        f"?range={range_}&interval={interval}&includePrePost=false"
    )
    try:
        with _client() as client:
            response = client.get(url)
            response.raise_for_status()
            payload = response.json()
    except Exception as exc:  # noqa: BLE001
        log.info("Yahoo chart %s failed: %s", symbol, exc)
        return {"bars": [], "meta": {}, "source": "Yahoo Finance", "available": False}
    results = ((payload.get("chart") or {}).get("result") or [])
    if not results:
        return {"bars": [], "meta": {}, "source": "Yahoo Finance", "available": False}
    result = results[0]
    meta = result.get("meta") or {}
    stamps = result.get("timestamp") or []
    quote_block = ((result.get("indicators") or {}).get("quote") or [{}])[0]
    bars = []
    for index, stamp in enumerate(stamps):
        close = _at(quote_block.get("close"), index)
        if close is None:
            continue
        open_ = _at(quote_block.get("open"), index)
        high = _at(quote_block.get("high"), index)
        low = _at(quote_block.get("low"), index)
        volume = _at(quote_block.get("volume"), index)
        if volume in (None, 0) and open_ == high == low == close:
            continue
        bars.append(
            {
                "time": datetime.fromtimestamp(int(stamp), tz=timezone.utc).isoformat(),
                "open": open_,
                "high": high,
                "low": low,
                "close": close,
                "volume": volume,
            }
        )
    packed = {
        "bars": bars,
        "meta": {
            "symbol": meta.get("symbol") or symbol,
            "name": meta.get("longName") or meta.get("shortName"),
            "exchange": meta.get("fullExchangeName") or meta.get("exchangeName"),
            "currency": meta.get("currency") or "HKD",
            "instrumentType": meta.get("instrumentType"),
            "timezone": meta.get("exchangeTimezoneName"),
        },
        "source": "Yahoo Finance public history",
        "available": bool(bars),
        "note": "Chart and recent bars are public Yahoo history. They are not IBKR live quotes.",
    }
    return _cache.set(key, packed, 120)


def news_for(symbol: str) -> list[dict[str, Any]]:
    key = f"news:{symbol}"
    cached = _cache.get(key)
    if cached is not None:
        return cached
    url = f"https://feeds.finance.yahoo.com/rss/2.0/headline?s={quote(symbol)}&region=US&lang=en-US"
    try:
        with _client() as client:
            response = client.get(url)
            response.raise_for_status()
            root = ET.fromstring(response.text)
    except Exception as exc:  # noqa: BLE001
        log.info("Yahoo news %s failed: %s", symbol, exc)
        return []
    items = []
    for node in root.findall("./channel/item")[:12]:
        title = (node.findtext("title") or "").strip()
        if not title:
            continue
        published = node.findtext("pubDate")
        iso = None
        if published:
            try:
                iso = parsedate_to_datetime(published).isoformat()
            except (TypeError, ValueError):
                iso = published
        items.append(
            {
                "title": title,
                "link": (node.findtext("link") or "").strip() or None,
                "published": iso,
                "source": "Yahoo Finance",
            }
        )
    return _cache.set(key, items, 180)


def fundamentals(item: Underlying) -> dict[str, Any]:
    if item.kind != "stock":
        return {
            "available": False,
            "reason": "Stock fundamentals are shown for the five stocks. Index pages show chart, news, and info.",
            "fields": {},
            "source": None,
        }
    key = f"fund:{item.yahoo}"
    cached = _cache.get(key)
    if cached is not None:
        return cached
    summary = _quote_summary(item.yahoo)
    if summary is None:
        payload = {
            "available": False,
            "reason": "Public fundamentals were not returned for this stock.",
            "fields": {},
            "profile": {},
            "source": "Yahoo Finance",
        }
        return _cache.set(key, payload, 60)
    profile = summary.get("assetProfile") or {}
    detail = summary.get("summaryDetail") or {}
    stats = summary.get("defaultKeyStatistics") or {}
    financial = summary.get("financialData") or {}
    fields = {
        "marketCap": _raw(detail.get("marketCap")),
        "trailingPE": _raw(detail.get("trailingPE")),
        "forwardPE": _raw(stats.get("forwardPE") or detail.get("forwardPE")),
        "eps": _raw(stats.get("trailingEps")),
        "dividendYield": _raw(detail.get("dividendYield")),
        "beta": _raw(stats.get("beta")),
        "sharesOutstanding": _raw(stats.get("sharesOutstanding")),
        "fiftyTwoWeekHigh": _raw(detail.get("fiftyTwoWeekHigh")),
        "fiftyTwoWeekLow": _raw(detail.get("fiftyTwoWeekLow")),
        "averageVolume": _raw(detail.get("averageVolume")),
        "revenue": _raw(financial.get("totalRevenue")),
        "profitMargins": _raw(financial.get("profitMargins")),
        "targetMeanPrice": _raw(financial.get("targetMeanPrice")),
        "recommendation": financial.get("recommendationKey"),
    }
    payload = {
        "available": any(value is not None for value in fields.values()),
        "reason": None,
        "fields": fields,
        "profile": {
            "sector": profile.get("sector"),
            "industry": profile.get("industry"),
            "website": profile.get("website"),
            "summary": profile.get("longBusinessSummary"),
            "employees": profile.get("fullTimeEmployees"),
            "country": profile.get("country"),
        },
        "source": "Yahoo Finance",
        "note": "Fundamentals are public Yahoo figures. Missing fields stay blank.",
    }
    return _cache.set(key, payload, 300)


def info_for(item: Underlying, chart_meta: dict[str, Any], profile: dict[str, Any] | None) -> dict[str, Any]:
    profile = profile or {}
    return {
        "name": item.name,
        "display": item.display,
        "kind": item.kind,
        "exchange": item.ib_exchange if item.kind == "index" else (chart_meta.get("exchange") or item.ib_exchange),
        "currency": chart_meta.get("currency") or "HKD",
        "ibConid": item.conid,
        "ibSymbol": item.ib_symbol,
        "ibExchange": item.ib_exchange,
        "sector": profile.get("sector"),
        "industry": profile.get("industry"),
        "website": profile.get("website"),
        "summary": profile.get("summary"),
        "employees": profile.get("employees"),
        "country": profile.get("country"),
    }


def _quote_summary(symbol: str) -> dict[str, Any] | None:
    crumb, cookies = _crumb()
    if not crumb:
        return None
    url = (
        "https://query2.finance.yahoo.com/v10/finance/quoteSummary/"
        f"{quote(symbol)}?modules=assetProfile,summaryDetail,defaultKeyStatistics,financialData"
        f"&crumb={quote(crumb)}"
    )
    try:
        with httpx.Client(timeout=20.0, follow_redirects=True, headers={"User-Agent": USER_AGENT}, cookies=cookies) as client:
            response = client.get(url)
            if response.status_code == 401:
                _yahoo_cookie["crumb"] = None
                crumb, cookies = _crumb(refresh=True)
                if not crumb:
                    return None
                url = (
                    "https://query2.finance.yahoo.com/v10/finance/quoteSummary/"
                    f"{quote(symbol)}?modules=assetProfile,summaryDetail,defaultKeyStatistics,financialData"
                    f"&crumb={quote(crumb)}"
                )
                response = client.get(url, cookies=cookies)
            response.raise_for_status()
            payload = response.json()
    except Exception as exc:  # noqa: BLE001
        log.info("Yahoo fundamentals %s failed: %s", symbol, exc)
        return None
    results = ((payload.get("quoteSummary") or {}).get("result") or [])
    return results[0] if results else None


def _crumb(refresh: bool = False) -> tuple[str | None, httpx.Cookies | None]:
    if not refresh and _yahoo_cookie.get("crumb") and _yahoo_cookie.get("cookies") is not None:
        return str(_yahoo_cookie["crumb"]), _yahoo_cookie["cookies"]
    try:
        with _client() as client:
            client.get("https://fc.yahoo.com")
            response = client.get("https://query1.finance.yahoo.com/v1/test/getcrumb")
            response.raise_for_status()
            crumb = response.text.strip()
            cookies = client.cookies
    except Exception as exc:  # noqa: BLE001
        log.info("Yahoo crumb failed: %s", exc)
        return None, None
    if not crumb or " " in crumb or len(crumb) > 40:
        return None, None
    _yahoo_cookie["crumb"] = crumb
    _yahoo_cookie["cookies"] = cookies
    return crumb, cookies


def _raw(value: Any) -> float | str | None:
    if value is None:
        return None
    if isinstance(value, dict):
        if "raw" in value:
            raw = value.get("raw")
            if isinstance(raw, str):
                return raw
            return parse_number(raw)
        return None
    if isinstance(value, str):
        return value
    return parse_number(value)


def _at(values: Any, index: int) -> float | None:
    if not isinstance(values, list) or index >= len(values):
        return None
    return parse_number(values[index])
