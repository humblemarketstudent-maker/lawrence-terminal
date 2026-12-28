"""Asia-Pacific rows for the economic calendar.

Reuters' public calendar page answers 401 (a bot wall, no event rows).
Bloomberg's public calendar page is a shell: the event grid is not in the
payload, and the embedded frame is a third-party widget that does not answer
here. Neither is used as a source.

Primary source: the TradingView public economic-calendar feed
(economic-calendar.tradingview.com/events), which carries China, Hong Kong,
Japan, Korea, Taiwan, India, Australia, New Zealand, and ASEAN releases.
Fallback: the Forex Factory public week feed, which the Render server has
been refused with HTTP 429 since 7 Dec 2026.

Only prints in those payloads are kept. A missing forecast, previous, or
actual stays blank. The last good result is kept on disk so a failed refresh
does not blank the panel.
"""

from __future__ import annotations

import json
import logging
import os
import re
import tempfile
import time
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import httpx

from app.schemas import EcoEvent

log = logging.getLogger(__name__)

SOURCE = "Forex Factory"
TV_SOURCE = "TradingView"
FEED_URL = "https://nfs.faireconomy.media/ff_calendar_thisweek.json"
TV_URL = "https://economic-calendar.tradingview.com/events"
HKT = ZoneInfo("Asia/Hong_Kong")

# Currency codes on the public feed, limited to the Asia-Pacific desk.
COUNTRIES = {
    "CNY": "China",
    "JPY": "Japan",
    "AUD": "Australia",
    "HKD": "Hong Kong",
    "KRW": "Korea",
    "TWD": "Taiwan",
    "INR": "India",
    "SGD": "Singapore",
    "MYR": "Malaysia",
    "IDR": "Indonesia",
    "THB": "Thailand",
    "PHP": "Philippines",
    "VND": "Vietnam",
    "NZD": "New Zealand",
}

# ISO country codes on the TradingView feed.
TV_COUNTRIES = {
    "CN": "China",
    "JP": "Japan",
    "AU": "Australia",
    "HK": "Hong Kong",
    "KR": "Korea",
    "TW": "Taiwan",
    "IN": "India",
    "SG": "Singapore",
    "MY": "Malaysia",
    "ID": "Indonesia",
    "TH": "Thailand",
    "PH": "Philippines",
    "VN": "Vietnam",
    "NZ": "New Zealand",
}

_MAJOR = re.compile(
    r"\b(cpi|gdp|pmi|ppi|trade balance|unemployment|employment|payrolls?|jobless|jobs|cash earnings|cash rate|official cash|policy rate|rate statement|retail sales|industrial production)\b",
    re.I,
)
_TV_MAJOR = re.compile(
    r"cpi|inflation|gdp|pmi|ppi|trade|unemploy|employment|payroll|jobless|rate decision|interest rate|policy rate|retail sales|industrial production|exports|imports|tankan",
    re.I,
)
_CPI = re.compile(r"\b(cpi|ppi|inflation)\b", re.I)
_LABOR = re.compile(r"\b(unemployment|employment|payrolls?|jobless|jobs|cash earnings|labour|labor)\b", re.I)
_RATES = re.compile(r"\b(cash rate|official cash|policy rate|rate decision|rate statement|interest rate)\b", re.I)
_PMI = re.compile(r"\bpmi\b|\bmanufacturing index\b", re.I)

NOTE = (
    "Asia-Pacific rows are the Forex Factory public calendar for the current week. "
    "Forecast and previous are that feed's prints. Actual is blank when the feed omits it. "
    "Times are Asia/Hong_Kong; the published clock is shown beside them when the source offset differs. "
    "Reuters and Bloomberg calendar pages did not return event rows, so those names are not used as the source. "
    "Hong Kong, Korea, Taiwan, India, and ASEAN appear only when this week's feed includes them."
)
TV_NOTE = (
    "Asia-Pacific rows are the TradingView public economic calendar for this week and next (medium and high "
    "importance, plus major low-importance releases such as CPI, GDP, jobs, trade, PMI, and rate decisions). "
    "Forecast, actual, and previous are that feed's prints and stay blank when the feed omits them. "
    "Times are Asia/Hong_Kong. Reuters and Bloomberg calendar pages did not return event rows, so those names "
    "are not used as the source."
)
FAILED_NOTE = "Asia-Pacific calendar did not respond. No Asia rows are shown."
STALE_NOTE = "The Asia-Pacific calendar refresh failed; showing the last successful download from {when}."

CACHE_PATH = os.environ.get("ASIA_CALENDAR_CACHE", os.path.join(tempfile.gettempdir(), "lawrence-asia-calendar.json"))
MAX_STALE = timedelta(days=8)


def _category(title: str) -> str:
    if _CPI.search(title):
        return "CPI"
    if _LABOR.search(title):
        return "LABOR"
    if _RATES.search(title):
        return "RATES"
    if _PMI.search(title):
        return "PMI"
    return "OTHER"


def _keep(impact: str, title: str) -> bool:
    level = (impact or "").strip().lower()
    if level == "holiday":
        return False
    if level in {"high", "medium"}:
        return True
    if level == "low":
        return _MAJOR.search(title) is not None
    return False


def _text(value: object) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def _offset_label(moment: datetime) -> str:
    offset = moment.utcoffset() or timedelta(0)
    minutes = int(offset.total_seconds() // 60)
    sign = "+" if minutes >= 0 else "-"
    hours, mins = divmod(abs(minutes), 60)
    if mins == 0:
        return f"UTC{sign}{hours}"
    return f"UTC{sign}{hours}:{mins:02d}"


def parse_asia_calendar(rows: list | None) -> list[EcoEvent]:
    """Turn feed rows into calendar events. Unknown countries and minor prints are dropped."""
    events: list[EcoEvent] = []
    seen: set[str] = set()
    for row in rows or []:
        if not isinstance(row, dict):
            continue
        country = str(row.get("country") or "").upper()
        region = COUNTRIES.get(country)
        title = str(row.get("title") or "").strip()
        raw_when = str(row.get("date") or "").strip()
        if not region or not title or not raw_when:
            continue
        if not _keep(str(row.get("impact") or ""), title):
            continue
        try:
            moment = datetime.fromisoformat(raw_when)
        except ValueError:
            continue
        if moment.tzinfo is None:
            continue
        hong_kong = moment.astimezone(HKT)
        source_clock = moment.strftime("%H:%M")
        desk_clock = hong_kong.strftime("%H:%M")
        source_time = f"{source_clock} {_offset_label(moment)}"
        if source_clock == desk_clock and hong_kong.utcoffset() == moment.utcoffset():
            source_time = None
        event_id = f"asia-{country}-{hong_kong.strftime('%Y%m%d%H%M')}-{title}"
        if event_id in seen:
            continue
        seen.add(event_id)
        impact = str(row.get("impact") or "").strip().lower()
        events.append(
            EcoEvent(
                id=event_id,
                date=hong_kong.date().isoformat(),
                time=f"{desk_clock} HKT",
                region=region,
                event=title,
                category=_category(title),  # type: ignore[arg-type]
                importance="high" if impact == "high" else "medium",
                consensus=None,
                actual=None,
                prior=None,
                unit="",
                consensusSample=False,
                actualSample=False,
                area="ASIA",
                source=SOURCE,
                sourceTime=source_time,
                consensusText=_text(row.get("forecast")),
                actualText=_text(row.get("actual")),
                priorText=_text(row.get("previous")),
            )
        )
    events.sort(key=lambda item: (item.date, item.time, item.event))
    return events


def _tv_value(value: object, unit: object, scale: object) -> str | None:
    if value is None or value == "":
        return None
    if isinstance(value, float):
        text = f"{value:.10g}"
    else:
        text = str(value).strip()
    unit_text = str(unit or "").strip()
    scale_text = str(scale or "").strip()
    if unit_text == "%":
        return f"{text}%"
    tail = " ".join(part for part in (unit_text, scale_text) if part)
    return f"{text} {tail}" if tail else text


def _tv_keep(importance: object, title: str) -> bool:
    try:
        level = int(importance)
    except (TypeError, ValueError):
        return False
    if level >= 0:
        return True
    return _TV_MAJOR.search(title) is not None


def parse_tradingview_calendar(rows: list | None) -> list[EcoEvent]:
    """Turn TradingView calendar rows into Asia-Pacific events."""
    events: list[EcoEvent] = []
    seen: set[str] = set()
    for row in rows or []:
        if not isinstance(row, dict):
            continue
        country = str(row.get("country") or "").upper()
        region = TV_COUNTRIES.get(country)
        title = str(row.get("title") or "").strip()
        raw_when = str(row.get("date") or "").strip()
        if not region or not title or not raw_when:
            continue
        if not _tv_keep(row.get("importance"), title):
            continue
        try:
            moment = datetime.fromisoformat(raw_when.replace("Z", "+00:00"))
        except ValueError:
            continue
        if moment.tzinfo is None:
            moment = moment.replace(tzinfo=timezone.utc)
        hong_kong = moment.astimezone(HKT)
        period = str(row.get("period") or "").strip()
        name = f"{title} ({period})" if period else title
        event_id = f"asia-tv-{country}-{hong_kong.strftime('%Y%m%d%H%M')}-{title}"
        if event_id in seen:
            continue
        seen.add(event_id)
        try:
            level = int(row.get("importance"))
        except (TypeError, ValueError):
            level = 0
        events.append(
            EcoEvent(
                id=event_id,
                date=hong_kong.date().isoformat(),
                time=f"{hong_kong.strftime('%H:%M')} HKT",
                region=region,
                event=name,
                category=_category(title),  # type: ignore[arg-type]
                importance="high" if level >= 1 else "medium",
                consensus=None,
                actual=None,
                prior=None,
                unit="",
                consensusSample=False,
                actualSample=False,
                area="ASIA",
                source=TV_SOURCE,
                sourceTime=None,
                consensusText=_tv_value(row.get("forecast"), row.get("unit"), row.get("scale")),
                actualText=_tv_value(row.get("actual"), row.get("unit"), row.get("scale")),
                priorText=_tv_value(row.get("previous"), row.get("unit"), row.get("scale")),
            )
        )
    events.sort(key=lambda item: (item.date, item.time, item.event))
    return events


def tv_window(now: datetime | None = None) -> tuple[datetime, datetime]:
    """Monday 00:00 HKT of the current week through the end of next week."""
    current = (now or datetime.now(HKT)).astimezone(HKT)
    monday = (current - timedelta(days=current.weekday())).replace(hour=0, minute=0, second=0, microsecond=0)
    return monday, monday + timedelta(days=14)


def _save_last_good(payload: dict) -> None:
    try:
        record = {
            "saved_at": time.time(),
            "note": payload.get("note"),
            "events": [event.model_dump() for event in payload.get("events") or []],
        }
        tmp = f"{CACHE_PATH}.tmp"
        with open(tmp, "w", encoding="utf-8") as handle:
            json.dump(record, handle)
        os.replace(tmp, CACHE_PATH)
    except Exception as exc:  # pragma: no cover - disk is best effort
        log.warning("asia calendar cache write failed: %s", exc)


def _load_last_good() -> dict | None:
    try:
        with open(CACHE_PATH, encoding="utf-8") as handle:
            record = json.load(handle)
        saved = datetime.fromtimestamp(float(record["saved_at"]), tz=HKT)
        if datetime.now(HKT) - saved > MAX_STALE:
            return None
        events = [EcoEvent(**row) for row in record.get("events") or []]
        if not events:
            return None
        when = saved.strftime("%d %b %H:%M HKT")
        return {"events": events, "note": f"{STALE_NOTE.format(when=when)} {record.get('note') or ''}".strip(), "ok": False}
    except FileNotFoundError:
        return None
    except Exception as exc:  # pragma: no cover
        log.warning("asia calendar cache read failed: %s", exc)
        return None


async def _fetch_tradingview(client: httpx.AsyncClient) -> list[EcoEvent]:
    start, end = tv_window()
    params = {
        "from": start.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z"),
        "to": end.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z"),
        "countries": ",".join(TV_COUNTRIES),
    }
    response = await client.get(
        TV_URL,
        params=params,
        headers={
            "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36",
            "Origin": "https://www.tradingview.com",
            "Referer": "https://www.tradingview.com/",
            "Accept": "application/json",
        },
    )
    response.raise_for_status()
    payload = response.json()
    rows = payload.get("result") if isinstance(payload, dict) else None
    if not isinstance(rows, list):
        raise ValueError("TradingView calendar payload has no result list")
    return parse_tradingview_calendar(rows)


async def _fetch_forex_factory(client: httpx.AsyncClient) -> list[EcoEvent]:
    response = await client.get(FEED_URL, headers={"User-Agent": "APEX Terminal research@apex-terminal.local", "Accept": "application/json"})
    response.raise_for_status()
    payload = response.json()
    if not isinstance(payload, list):
        raise ValueError("Forex Factory payload is not a list")
    return parse_asia_calendar(payload)


async def fetch_asia_calendar(previous: dict | None = None) -> dict:
    """TradingView first, Forex Factory second, then the last good download.

    A failure never replaces rows that were downloaded earlier. The result
    carries ok so the caller can tell a fresh download from a fallback.
    """
    errors: list[str] = []
    async with httpx.AsyncClient(timeout=httpx.Timeout(15.0, connect=5.0), follow_redirects=True) as client:
        for name, fetch, note in (
            (TV_SOURCE, _fetch_tradingview, TV_NOTE),
            (SOURCE, _fetch_forex_factory, NOTE),
        ):
            try:
                events = await fetch(client)
            except Exception as exc:
                errors.append(f"{name}: {exc}")
                continue
            if events:
                result = {"events": events, "note": note, "ok": True}
                _save_last_good(result)
                return result
            errors.append(f"{name}: no Asia rows")
    log.warning("asia calendar failed: %s", "; ".join(errors))
    if previous and previous.get("events"):
        kept = dict(previous)
        kept["ok"] = False
        return kept
    cached = _load_last_good()
    if cached:
        return cached
    return {"events": [], "note": FAILED_NOTE, "ok": False}
