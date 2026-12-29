"""Public HKEX widget client. No API key. Delayed exchange quotes only."""

from __future__ import annotations

import json
import logging
import re
import time
from typing import Any
from urllib.parse import unquote, urlencode

import httpx

from app.cache import TtlCache
from app.numbers import parse_int, parse_number

log = logging.getLogger("option-terminal.hkex")

WIDGET_BASE = "https://www1.hkex.com.hk/hkexwidget/data"
TOKEN_PAGE = "https://www.hkex.com.hk/Market-Data/Securities-Prices/Equities/Equities-Quote?sym=5&sc_lang=en"
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)
_TOKEN_RE = re.compile(r'return\s+"([^"]+)"')

_cache = TtlCache()
_token: dict[str, Any] = {"value": None, "fetched": 0.0}


def _headers(accept: str = "*/*") -> dict[str, str]:
    return {
        "User-Agent": USER_AGENT,
        "Referer": "https://www.hkex.com.hk/",
        "Accept": accept,
        "Accept-Language": "en-US,en;q=0.9",
    }


def _client() -> httpx.Client:
    return httpx.Client(timeout=20.0, follow_redirects=True, headers=_headers())


def get_token(refresh: bool = False) -> str:
    age = time.time() - float(_token["fetched"] or 0)
    if not refresh and _token["value"] and age < 1800:
        return str(_token["value"])
    with _client() as client:
        response = client.get(TOKEN_PAGE, headers=_headers("text/html"))
        response.raise_for_status()
        html = response.text
    token = None
    for match in _TOKEN_RE.finditer(html):
        candidate = match.group(1)
        if candidate and candidate != "Base64-AES-Encrypted-Token":
            token = unquote(candidate)
            break
    if not token:
        raise RuntimeError("HKEX widget token was not on the public quote page")
    _token["value"] = token
    _token["fetched"] = time.time()
    return token


def _unwrap_jsonp(raw: str) -> dict[str, Any]:
    body = raw.strip()
    if body.startswith("cb("):
        body = body[3:]
    if body.endswith(");"):
        body = body[:-2]
    elif body.endswith(")"):
        body = body[:-1]
    payload = json.loads(body)
    return payload.get("data") or {}


def call_widget(api: str, **params: Any) -> dict[str, Any]:
    last_error: Exception | None = None
    for attempt in range(2):
        token = get_token(refresh=attempt == 1)
        query = {
            "lang": "eng",
            "token": token,
            "qid": str(int(time.time() * 1000)),
            "callback": "cb",
        }
        query.update({key: value for key, value in params.items() if value is not None})
        url = f"{WIDGET_BASE}/{api}?{urlencode(query)}"
        try:
            with _client() as client:
                response = client.get(url)
                if response.status_code in {401, 403} and attempt == 0:
                    continue
                response.raise_for_status()
                data = _unwrap_jsonp(response.text)
        except Exception as exc:  # noqa: BLE001 — surface as feed miss
            last_error = exc
            log.info("HKEX %s failed: %s", api, exc)
            continue
        code = str(data.get("responsecode") or "")
        if code and code not in {"000", "0"}:
            last_error = RuntimeError(f"HKEX {api} {code}: {data.get('responsemsg')}")
            if attempt == 0:
                continue
            raise last_error
        return data
    if last_error:
        raise last_error
    raise RuntimeError(f"HKEX {api} returned no data")


def _side(block: dict[str, Any] | None) -> dict[str, float | int | None]:
    row = block or {}
    return {
        "bid": parse_number(row.get("bd")),
        "ask": parse_number(row.get("as")),
        "last": parse_number(row.get("ls")),
        "volume": parse_int(row.get("vo")),
        "openInterest": parse_int(row.get("oi")),
        "impliedVolatility": parse_number(row.get("iv")),
    }


def index_quotes() -> dict[str, dict[str, Any]]:
    cached = _cache.get("index-quotes")
    if cached is not None:
        return cached
    data = call_widget("getmarketoverview")
    out: dict[str, dict[str, Any]] = {}
    for row in data.get("indices") or []:
        ric = str(row.get("ric") or "")
        price = parse_number(row.get("ls")) or parse_number(row.get("hc"))
        if not ric or price is None:
            continue
        out[ric] = {
            "name": row.get("nm_l") or row.get("nm_s"),
            "price": price,
            "previousClose": parse_number(row.get("hc")),
            "change": parse_number(row.get("nc")),
            "changePct": parse_number(row.get("pc")),
            "open": parse_number(row.get("op")),
            "high": parse_number(row.get("hi")),
            "low": parse_number(row.get("lo")),
            "asOf": _stamp(row.get("date"), row.get("tm")),
            "currency": "HKD",
            "source": "HKEX",
        }
    return _cache.set("index-quotes", out, 20)


def _scaled(value: Any, unit: Any) -> float | None:
    number = parse_number(value)
    if number is None:
        return None
    scale = {"K": 1_000, "M": 1_000_000, "B": 1_000_000_000, "T": 1_000_000_000_000}.get(str(unit or "").strip().upper())
    return number * scale if scale else number


def stock_quote(code: str) -> dict[str, Any] | None:
    key = f"stock:{code}"
    cached = _cache.get(key)
    if cached is not None:
        return cached
    data = call_widget("getequityquote", sym=code)
    quote = data.get("quote") or {}
    price = parse_number(quote.get("ls")) or parse_number(quote.get("hc"))
    if price is None:
        return None
    payload = {
        "name": quote.get("nm"),
        "price": price,
        "previousClose": parse_number(quote.get("hc")),
        "change": parse_number(quote.get("nc")),
        "changePct": parse_number(quote.get("pc")),
        "open": parse_number(quote.get("op")),
        "high": parse_number(quote.get("hi")),
        "low": parse_number(quote.get("lo")),
        "volume": _scaled(quote.get("vo"), quote.get("vo_u")),
        "turnover": _scaled(quote.get("am"), quote.get("am_u")),
        "lot": parse_int(quote.get("lot")),
        "currency": quote.get("ccy") or "HKD",
        "asOf": quote.get("db_updatetime") or None,
        "source": "HKEX",
    }
    return _cache.set(key, payload, 20)


def _contract_expiries(ats: str) -> list[dict[str, str]]:
    key = f"exp:{ats}"
    cached = _cache.get(key)
    if cached is not None:
        return cached
    data = call_widget("getoptioncontractlist", ats=ats, type=1)
    rows = []
    for item in data.get("conlist") or []:
        expiry_id = str(item.get("id") or "").strip()
        label = str(item.get("mon") or expiry_id).strip()
        if expiry_id:
            rows.append({"id": expiry_id, "label": label})
    return _cache.set(key, rows, 120)


def option_expiries(ats: str) -> list[dict[str, str]]:
    return _contract_expiries(ats)


def weekly_option_expiries(ats: str) -> list[dict[str, str]]:
    """Weekly contracts use the monthly HKATS code plus W, e.g. HSIW or TCHW."""
    return _contract_expiries(f"{ats}W")


def option_chain(ats: str, expiry_id: str) -> dict[str, Any]:
    key = f"chain:{ats}:{expiry_id}"
    cached = _cache.get(key)
    if cached is not None:
        return cached
    probe = call_widget("getderivativesoption", ats=ats, type=1, con=expiry_id)
    lo = str(probe.get("min") or "").replace(",", "").strip()
    hi = str(probe.get("max") or "").replace(",", "").strip()
    chain = probe
    if lo and hi:
        chain = call_widget("getderivativesoption", ats=ats, type=1, con=expiry_id, fr=lo, to=hi)
    rows = []
    for item in chain.get("optionlist") or []:
        strike = parse_number(item.get("strike"))
        if strike is None:
            continue
        rows.append(
            {
                "strike": strike,
                "call": _side(item.get("c") if isinstance(item.get("c"), dict) else None),
                "put": _side(item.get("p") if isinstance(item.get("p"), dict) else None),
            }
        )
    payload = {
        "asOf": _clean_stamp(chain.get("lastupd") or probe.get("lastupd")),
        "minStrike": parse_number(chain.get("min") or probe.get("min")),
        "maxStrike": parse_number(chain.get("max") or probe.get("max")),
        "rows": rows,
        "source": "HKEX",
    }
    return _cache.set(key, payload, 30)


def _clean_stamp(value: Any) -> str | None:
    text = str(value or "").strip()
    if not text or text in {"-", "—"}:
        return None
    return text


def _stamp(date_text: Any, time_text: Any) -> str | None:
    date_part = _clean_stamp(date_text) or ""
    time_part = _clean_stamp(time_text) or ""
    if date_part and time_part:
        return f"{date_part} {time_part} HKT"
    return date_part or time_part or None
