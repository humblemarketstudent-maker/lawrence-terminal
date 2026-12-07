"""Asia-Pacific rows for the economic calendar.

Reuters' public calendar page answers 401 (a bot wall, no event rows).
Bloomberg's public calendar page is a shell: the event grid is not in the
payload, and the embedded frame is a third-party widget that does not answer
here. Neither is used as a source.

The rows below come from the Forex Factory public week feed. Only prints in
that payload are kept. A missing forecast, previous, or actual stays blank.
"""

from __future__ import annotations

import logging
import re
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import httpx

from app.schemas import EcoEvent

log = logging.getLogger(__name__)

SOURCE = "Forex Factory"
FEED_URL = "https://nfs.faireconomy.media/ff_calendar_thisweek.json"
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

_MAJOR = re.compile(
    r"\b(cpi|gdp|pmi|ppi|trade balance|unemployment|employment|payrolls?|jobless|jobs|cash earnings|cash rate|official cash|policy rate|rate statement|retail sales|industrial production)\b",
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
FAILED_NOTE = "Asia-Pacific calendar did not respond. No Asia rows are shown."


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


async def fetch_asia_calendar() -> dict:
    """Public week feed. Failure returns no rows rather than a filled-in calendar."""
    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(12.0, connect=4.0), follow_redirects=True) as client:
            response = await client.get(FEED_URL, headers={"User-Agent": "APEX Terminal research@apex-terminal.local", "Accept": "application/json"})
            response.raise_for_status()
            payload = response.json()
    except Exception as exc:
        log.warning("asia calendar failed: %s", exc)
        return {"events": [], "note": FAILED_NOTE}
    if not isinstance(payload, list):
        return {"events": [], "note": FAILED_NOTE}
    return {"events": parse_asia_calendar(payload), "note": NOTE}
