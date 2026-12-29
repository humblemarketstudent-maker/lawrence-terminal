"""HKEX daily short-selling turnover and SFC weekly aggregated short positions."""

from __future__ import annotations

import csv
import io
import logging
import re
from datetime import datetime
from typing import Any
import httpx

from app.cache import TtlCache
from app.numbers import parse_int, parse_number

log = logging.getLogger("option-terminal.shortsell")
_cache = TtlCache()

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)
HKEX_CLOSE = "https://www.hkex.com.hk/eng/stat/smstat/ssturnover/ncms/ashtmain.htm"
HKEX_MORNING = "https://www.hkex.com.hk/eng/stat/smstat/ssturnover/ncms/mshtmain.htm"
SFC_PAGE = (
    "https://www.sfc.hk/en/Regulatory-functions/Market/Short-position-reporting/"
    "Aggregated-reportable-short-positions-of-specified-shares"
)
_DATE_RE = re.compile(r"TRADING DATE\s*:\s*(\d{1,2}\s+[A-Z]{3}\s+\d{4})", re.I)
_ROW_RE = re.compile(
    r"^\s*(\d+)\s+(.+?)\s+([\d,]+)\s+([\d,]+)\s*$"
)
_CSV_RE = re.compile(
    r"https://www\.sfc\.hk/-/media/EN/pdf/spr/\d{4}/\d{2}/\d{2}/"
    r"Short_Position_Reporting_Aggregated_Data_\d{8}\.csv[^\"'\s]*"
)


def _client() -> httpx.Client:
    return httpx.Client(
        timeout=25.0,
        follow_redirects=True,
        headers={"User-Agent": USER_AGENT, "Accept": "*/*"},
    )


def parse_hkex_report(text: str, session: str, source_url: str) -> dict[str, Any]:
    date_match = _DATE_RE.search(text or "")
    trading_date = None
    if date_match:
        try:
            trading_date = datetime.strptime(date_match.group(1).title(), "%d %b %Y").date().isoformat()
        except ValueError:
            trading_date = date_match.group(1)
    rows: dict[str, dict[str, Any]] = {}
    for line in (text or "").splitlines():
        match = _ROW_RE.match(line)
        if not match:
            continue
        code = str(int(match.group(1)))
        rows[code] = {
            "code": code,
            "name": match.group(2).strip(),
            "shares": parse_int(match.group(3)),
            "turnover": parse_number(match.group(4)),
        }
    return {
        "tradingDate": trading_date,
        "session": session,
        "source": "HKEX",
        "sourceUrl": source_url,
        "rows": rows,
    }


def parse_sfc_csv(text: str, source_url: str) -> dict[str, Any]:
    reader = csv.DictReader(io.StringIO(text or ""))
    rows: dict[str, dict[str, Any]] = {}
    report_date = None
    for raw in reader:
        code_raw = (raw.get("Stock Code") or "").strip()
        if not code_raw.isdigit():
            continue
        code = str(int(code_raw))
        date_text = (raw.get("Date") or "").strip()
        if date_text and report_date is None:
            report_date = _sfc_date(date_text)
        rows[code] = {
            "code": code,
            "name": (raw.get("Stock Name") or "").strip() or None,
            "date": _sfc_date(date_text) if date_text else report_date,
            "shares": parse_int(raw.get("Aggregated Reportable Short Positions (Shares)")),
            "valueHkd": parse_number(raw.get("Aggregated Reportable Short Positions (HK$)")),
        }
    return {
        "reportDate": report_date,
        "source": "SFC",
        "sourceUrl": source_url,
        "rows": rows,
    }


def _sfc_date(text: str) -> str | None:
    value = (text or "").strip()
    for fmt in ("%d/%m/%Y", "%Y-%m-%d", "%d-%m-%Y"):
        try:
            return datetime.strptime(value, fmt).date().isoformat()
        except ValueError:
            continue
    return value or None


def _fetch_text(url: str) -> str:
    with _client() as client:
        response = client.get(url)
        response.raise_for_status()
        return response.text


def hkex_daily() -> dict[str, Any] | None:
    cached = _cache.get("hkex-daily")
    if cached is not None:
        return cached
    morning: dict[str, Any] | None = None
    for session, url in (("day close", HKEX_CLOSE), ("morning close", HKEX_MORNING)):
        try:
            parsed = parse_hkex_report(_fetch_text(url), session, url)
        except Exception as exc:  # noqa: BLE001
            log.info("HKEX short-sell %s failed: %s", session, exc)
            continue
        if not parsed["rows"]:
            continue
        if session == "day close":
            return _cache.set("hkex-daily", parsed, 300)
        morning = parsed
    if morning:
        return _cache.set("hkex-daily", morning, 300)
    return None


def sfc_weekly(limit: int = 4) -> list[dict[str, Any]]:
    cached = _cache.get("sfc-weekly")
    if cached is not None:
        return cached
    try:
        html = _fetch_text(SFC_PAGE)
    except Exception as exc:  # noqa: BLE001
        log.info("SFC short-position page failed: %s", exc)
        return []
    urls: list[str] = []
    seen: set[str] = set()
    for match in _CSV_RE.finditer(html):
        url = match.group(0)
        key = url.split("?")[0]
        if key in seen:
            continue
        seen.add(key)
        urls.append(url)
        if len(urls) >= limit:
            break
    reports: list[dict[str, Any]] = []
    for url in urls:
        try:
            reports.append(parse_sfc_csv(_fetch_text(url), url.split("?")[0]))
        except Exception as exc:  # noqa: BLE001
            log.info("SFC CSV %s failed: %s", url, exc)
    return _cache.set("sfc-weekly", reports, 1800)


def for_stock(code: str, daily_turnover: float | None, daily_volume: float | None) -> dict[str, Any]:
    stem = str(int(code)) if str(code).isdigit() else str(code)
    daily = hkex_daily()
    weekly = sfc_weekly()
    hkex_row = (daily or {}).get("rows", {}).get(stem) if daily else None
    short_turnover = hkex_row.get("turnover") if hkex_row else None
    share = None
    if short_turnover is not None and daily_turnover not in (None, 0):
        share = short_turnover / daily_turnover * 100.0
    history = []
    for report in weekly:
        row = report.get("rows", {}).get(stem)
        history.append(
            {
                "date": (row or {}).get("date") or report.get("reportDate"),
                "shares": None if row is None else row.get("shares"),
                "valueHkd": None if row is None else row.get("valueHkd"),
                "name": None if row is None else row.get("name"),
                "sourceUrl": report.get("sourceUrl"),
            }
        )
    latest = history[0] if history else None
    return {
        "applicable": True,
        "hkex": {
            "tradingDate": None if daily is None else daily.get("tradingDate"),
            "session": None if daily is None else daily.get("session"),
            "shares": None if hkex_row is None else hkex_row.get("shares"),
            "turnover": short_turnover,
            "name": None if hkex_row is None else hkex_row.get("name"),
            "source": "HKEX daily short selling turnover",
            "sourceUrl": None if daily is None else daily.get("sourceUrl"),
            "available": hkex_row is not None,
        },
        "cashTurnover": {
            "turnover": daily_turnover,
            "volume": daily_volume,
            "source": "HKEX daily turnover",
        },
        "shortShareOfTurnoverPct": share,
        "sfc": {
            "reportDate": None if latest is None else latest.get("date"),
            "shares": None if latest is None else latest.get("shares"),
            "valueHkd": None if latest is None else latest.get("valueHkd"),
            "name": None if latest is None else latest.get("name"),
            "source": "SFC weekly aggregated reportable short positions",
            "sourceUrl": None if latest is None else latest.get("sourceUrl"),
            "available": bool(latest and latest.get("shares") is not None),
            "history": history,
        },
        "note": (
            "Short-selling figures are the HKEX daily report and the SFC weekly CSV. "
            "A blank field means that report did not list this stock. Dates are the report dates."
        ),
    }


def not_applicable() -> dict[str, Any]:
    return {
        "applicable": False,
        "hkex": None,
        "cashTurnover": None,
        "shortShareOfTurnoverPct": None,
        "sfc": None,
        "note": "HKEX daily short-selling turnover and the SFC weekly short-position CSV cover the five stocks, not the indices.",
    }
