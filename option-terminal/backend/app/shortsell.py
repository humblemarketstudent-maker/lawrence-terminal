"""HKEX daily short-selling turnover and SFC weekly aggregated short positions."""

from __future__ import annotations

import csv
import html
import io
import logging
import re
from datetime import date, datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo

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
HKEX_DAYQUOT = "https://www.hkex.com.hk/eng/stat/smstat/dayquot/d{stamp}e.htm"
SFC_PAGE = (
    "https://www.sfc.hk/en/Regulatory-functions/Market/Short-position-reporting/"
    "Aggregated-reportable-short-positions-of-specified-shares"
)
_DATE_RE = re.compile(r"TRADING DATE\s*:\s*(\d{1,2}\s+[A-Z]{3}\s+\d{4})", re.I)
_ROW_RE = re.compile(
    r"^\s*(\d+)\s+(.+?)\s+([\d,]+)\s+([\d,]+)\s*$"
)
_DAYQUOT_ROW_RE = re.compile(
    r"^\s*(\d+)\s+(.+?)\s+([\d,]+)\s+([\d,]+)\s+([\d,]+)\s+([\d,]+)\s*$"
)
_DAYQUOT_DATE_RE = re.compile(r"\b(\d{2})/(\d{2})/(\d{4})\b")
_DAYQUOT_FILE_RE = re.compile(r"d(\d{2})(\d{2})(\d{2})e\.htm", re.I)
_SHORT_START_RE = re.compile(r'name\s*=\s*"short_selling"', re.I)
_SHORT_END_RE = re.compile(r'name\s*=\s*"adj_short"', re.I)
_CASH_STAMP_RE = re.compile(r"(\d{1,2}\s+[A-Za-z]{3}\s+\d{4})")
_CSV_RE = re.compile(
    r"https://www\.sfc\.hk/-/media/EN/pdf/spr/\d{4}/\d{2}/\d{2}/"
    r"Short_Position_Reporting_Aggregated_Data_\d{8}\.csv[^\"'\s]*"
)


def _client(timeout: float = 25.0) -> httpx.Client:
    return httpx.Client(
        timeout=timeout,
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


def parse_dayquot_shortsell(text: str, source_url: str) -> dict[str, Any]:
    start = _SHORT_START_RE.search(text or "")
    rows: dict[str, dict[str, Any]] = {}
    if start:
        end = _SHORT_END_RE.search(text, start.end())
        chunk = text[start.end() : end.start() if end else None]
        for line in chunk.splitlines():
            match = _DAYQUOT_ROW_RE.match(html.unescape(line))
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
        "tradingDate": _dayquot_date(text, source_url),
        "session": "day close",
        "source": "HKEX",
        "sourceUrl": source_url,
        "rows": rows,
        "note": (
            "Today's HKEX short-selling page is not published yet. "
            "Figures are the latest published HKEX daily short-selling report."
        ),
    }


def _dayquot_date(text: str, source_url: str) -> str | None:
    match = _DAYQUOT_DATE_RE.search((text or "")[:4000])
    if match:
        try:
            return date(int(match.group(3)), int(match.group(2)), int(match.group(1))).isoformat()
        except ValueError:
            pass
    file_match = _DAYQUOT_FILE_RE.search(source_url or "")
    if not file_match:
        return None
    year, month, day = file_match.groups()
    try:
        return date(2000 + int(year), int(month), int(day)).isoformat()
    except ValueError:
        return None


def _fetch_text(url: str, timeout: float = 25.0) -> str:
    with _client(timeout) as client:
        response = client.get(url)
        response.raise_for_status()
        return response.text


def _latest_dayquot() -> dict[str, Any] | None:
    today = datetime.now(ZoneInfo("Asia/Hong_Kong")).date()
    for offset in range(0, 14):
        day = today - timedelta(days=offset)
        url = HKEX_DAYQUOT.format(stamp=day.strftime("%y%m%d"))
        try:
            parsed = parse_dayquot_shortsell(_fetch_text(url, timeout=90.0), url)
        except Exception as exc:  # noqa: BLE001
            log.info("HKEX daily quotations %s failed: %s", url, exc)
            continue
        if parsed["rows"] and parsed.get("tradingDate"):
            return parsed
    return None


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
    published = _latest_dayquot()
    if published:
        return _cache.set("hkex-daily", published, 600)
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


def _cash_date(as_of: str | None) -> str | None:
    match = _CASH_STAMP_RE.search(as_of or "")
    if not match:
        return None
    try:
        return datetime.strptime(match.group(1).title(), "%d %b %Y").date().isoformat()
    except ValueError:
        return None


def for_stock(
    code: str,
    daily_turnover: float | None,
    daily_volume: float | None,
    cash_as_of: str | None = None,
) -> dict[str, Any]:
    stem = str(int(code)) if str(code).isdigit() else str(code)
    daily = hkex_daily()
    weekly = sfc_weekly()
    hkex_row = (daily or {}).get("rows", {}).get(stem) if daily else None
    short_turnover = hkex_row.get("turnover") if hkex_row else None
    share = None
    cash_date = _cash_date(cash_as_of)
    report_date = None if daily is None else daily.get("tradingDate")
    if (
        short_turnover is not None
        and daily_turnover not in (None, 0)
        and cash_date
        and report_date
        and cash_date == report_date
    ):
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
        "note": (daily or {}).get("note")
        or (
            "Short-selling figures are the HKEX daily report and the SFC weekly CSV. "
            "A blank field means that report did not list this stock. Dates are the report dates."
        ),
    }


def skipped(reason: str) -> dict[str, Any]:
    return {
        "applicable": True,
        "hkex": {
            "tradingDate": None,
            "session": None,
            "shares": None,
            "turnover": None,
            "name": None,
            "source": "HKEX daily short selling turnover",
            "sourceUrl": None,
            "available": False,
        },
        "cashTurnover": None,
        "shortShareOfTurnoverPct": None,
        "sfc": {
            "reportDate": None,
            "shares": None,
            "valueHkd": None,
            "name": None,
            "source": "SFC weekly aggregated reportable short positions",
            "sourceUrl": None,
            "available": False,
            "history": [],
        },
        "note": reason,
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
