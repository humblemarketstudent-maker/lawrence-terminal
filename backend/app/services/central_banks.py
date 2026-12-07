"""Policy rates and the next decision date from public central-bank pages.

Each row is filled only from a page that responded. A missing rate or date
stays blank. MAS has no policy interest rate; the row says so when the
statement is the exchange-rate band. RBNZ's site did not respond from this
desk, so that row stays blank rather than using a substitute series.
"""

from __future__ import annotations

import asyncio
import logging
import re
from datetime import date, datetime
from zoneinfo import ZoneInfo

import httpx
from bs4 import BeautifulSoup

from app.schemas import CentralBankBoard, CentralBankRow
from app.util import num

log = logging.getLogger(__name__)

UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)
HKT = ZoneInfo("Asia/Hong_Kong")
SYDNEY = ZoneInfo("Australia/Sydney")
NOTE = (
    "Public pages only. A rate or a date that was not on the page is left blank. "
    "Clock times are converted to Asia/Hong_Kong when the source publishes one. "
    "A date with no clock time is shown as published and is not shifted into another day."
)

_MONTHS = {
    "jan": 1, "feb": 2, "mar": 3, "apr": 4, "may": 5, "jun": 6,
    "jul": 7, "aug": 8, "sep": 9, "oct": 10, "nov": 11, "dec": 12,
}
_FED_RANGE = re.compile(
    r"target range for the federal funds rate at\s+"
    r"(\d+(?:-\d+/\d+)?)\s+to\s+(\d+(?:-\d+/\d+)?)\s+percent",
    re.IGNORECASE,
)


def _fmt(day: date) -> str:
    return f"{day.day} {day.strftime('%b')} {day.year}"


def _span(start: date, end: date) -> str:
    if start == end:
        return _fmt(start)
    if start.year == end.year and start.month == end.month:
        return f"{start.day}–{end.day} {end.strftime('%b')} {end.year}"
    return f"{_fmt(start)} – {_fmt(end)}"


def _fraction(token: str) -> float | None:
    match = re.fullmatch(r"(\d+)(?:-(\d+)/(\d+))?", token.strip())
    if not match:
        return num(token)
    whole = int(match.group(1))
    if not match.group(2):
        return float(whole)
    return whole + int(match.group(2)) / int(match.group(3))


def _pct(value: float) -> str:
    return f"{value:.2f}%"


def _row(
    bank_id: str,
    bank: str,
    rate_label: str,
    *,
    rate_text: str | None = None,
    as_of: str | None = None,
    next_decision: str | None = None,
    next_hkt: str | None = None,
    source: str,
    note: str | None = None,
) -> CentralBankRow:
    if rate_text and next_decision:
        status = "ok"
    elif rate_text or next_decision or (note and "did not respond" not in note and "not fetched" not in note):
        status = "partial"
    else:
        status = "unavailable"
    return CentralBankRow(
        id=bank_id,
        bank=bank,
        rateLabel=rate_label,
        rateText=rate_text,
        asOf=as_of,
        nextDecision=next_decision,
        nextHkt=next_hkt,
        source=source,
        status=status,  # type: ignore[arg-type]
        note=note,
    )


def _unavailable(bank_id: str, bank: str, rate_label: str, source: str, note: str) -> CentralBankRow:
    return CentralBankRow(
        id=bank_id,
        bank=bank,
        rateLabel=rate_label,
        source=source,
        status="unavailable",
        note=note,
    )


def parse_fed_statement(html: str) -> tuple[float, float] | None:
    match = _FED_RANGE.search(BeautifulSoup(html, "lxml").get_text(" ", strip=True))
    if not match:
        return None
    low = _fraction(match.group(1))
    high = _fraction(match.group(2))
    if low is None or high is None:
        return None
    return low, high


def _meeting_bounds(year: int, month_name: str, date_text: str) -> tuple[date, date] | None:
    cleaned = date_text.replace("*", " ").strip()
    if "notation" in cleaned.lower():
        return None
    parts = re.split(r"\s*/\s*", month_name.strip())
    start_month = _MONTHS.get(parts[0][:3].lower())
    end_month = _MONTHS.get(parts[-1][:3].lower()) if parts else None
    if start_month is None or end_month is None:
        return None
    days = [int(item) for item in re.findall(r"\d+", cleaned)]
    if not days:
        return None
    end_year = year
    if end_month < start_month:
        end_year = year + 1
    end_day = days[-1]
    if len(parts) == 1 and end_day < days[0]:
        end_month = start_month + 1
        if end_month == 13:
            end_month = 1
            end_year = year + 1
    try:
        return date(year, start_month, days[0]), date(end_year, end_month, end_day)
    except ValueError:
        return None


def parse_fomc_calendar(html: str, today: date) -> tuple[tuple[date, date] | None, str | None]:
    """Next meeting window, and the path of the latest statement already linked."""
    soup = BeautifulSoup(html, "lxml")
    upcoming: list[tuple[date, date]] = []
    statements: list[tuple[date, str]] = []
    for heading in soup.find_all("h4"):
        year_match = re.search(r"(20\d{2})\s+FOMC", heading.get_text(" ", strip=True))
        if not year_match:
            continue
        year = int(year_match.group(1))
        panel = heading.find_parent("div", class_="panel")
        if panel is None:
            continue
        for row in panel.select(".fomc-meeting"):
            month_el = row.select_one(".fomc-meeting__month")
            date_el = row.select_one(".fomc-meeting__date")
            if month_el is None or date_el is None:
                continue
            bounds = _meeting_bounds(year, month_el.get_text(" ", strip=True), date_el.get_text(" ", strip=True))
            if bounds is None:
                continue
            if bounds[1] >= today:
                upcoming.append(bounds)
            for anchor in row.find_all("a", href=True):
                if re.search(r"monetary20\d{6}a\.htm", anchor["href"]) and bounds[1] <= today:
                    statements.append((bounds[1], anchor["href"]))
    upcoming.sort(key=lambda item: item[1])
    statements.sort(key=lambda item: item[0])
    return (upcoming[0] if upcoming else None), (statements[-1][1] if statements else None)


def parse_ecb_rates(html: str) -> tuple[float, float | None, float | None, str] | None:
    soup = BeautifulSoup(html, "lxml")
    table = soup.find("table")
    if table is None:
        return None
    for row in table.find_all("tr"):
        cells = [cell.get_text(" ", strip=True) for cell in row.find_all("td")]
        if len(cells) < 6 or not re.fullmatch(r"\d+(?:\.\d+)?", cells[2]):
            continue
        deposit = num(cells[2])
        if deposit is None:
            continue
        year = cells[0] if re.fullmatch(r"20\d{2}", cells[0]) else ""
        when = " ".join(part for part in (cells[1], year) if part).strip()
        return deposit, num(cells[3]) if cells[3] != "-" else None, num(cells[5]) if cells[5] != "-" else None, when
    return None


def parse_ecb_calendar(html: str, today: date) -> date | None:
    soup = BeautifulSoup(html, "lxml")
    found: list[date] = []
    for term in soup.find_all("dt"):
        match = re.fullmatch(r"(\d{2})/(\d{2})/(\d{4})", term.get_text(" ", strip=True))
        if not match:
            continue
        try:
            day = date(int(match.group(3)), int(match.group(2)), int(match.group(1)))
        except ValueError:
            continue
        detail = term.find_next_sibling("dd")
        label = detail.get_text(" ", strip=True).lower() if detail else ""
        if "monetary policy meeting" in label and "day 2" in label and day >= today:
            found.append(day)
    return min(found) if found else None


def parse_rba_cash(html: str) -> tuple[float, str, tuple[int, int] | None] | None:
    soup = BeautifulSoup(html, "lxml")
    release = re.search(r"media release is issued at\s+(\d{1,2})\.(\d{2})\s*pm", soup.get_text(" ", strip=True), re.I)
    clock = (int(release.group(1)), int(release.group(2))) if release else None
    for row in soup.select("tbody tr"):
        header = row.find("th")
        cells = row.find_all("td")
        if header is None or len(cells) < 2:
            continue
        rate = num(cells[1].get_text(" ", strip=True))
        if rate is None:
            continue
        return rate, header.get_text(" ", strip=True), clock
    return None


def _rba_span(year: int, cell: str) -> tuple[date, date] | None:
    text = cell.replace("–", "-").replace("—", "-")
    match = re.search(r"(\d{1,2})(?:\s*-\s*(\d{1,2}))?\s+([A-Za-z]+)", text)
    if not match:
        return None
    month = _MONTHS.get(match.group(3)[:3].lower())
    if month is None:
        return None
    start_day = int(match.group(1))
    end_day = int(match.group(2) or match.group(1))
    try:
        return date(year, month, start_day), date(year, month, end_day)
    except ValueError:
        return None


def parse_rba_schedule(html: str, today: date) -> tuple[date, date] | None:
    soup = BeautifulSoup(html, "lxml")
    found: list[tuple[date, date]] = []
    for table in soup.find_all("table"):
        caption = table.find("caption")
        if caption is None:
            continue
        label = caption.get_text(" ", strip=True)
        year_match = re.search(r"(20\d{2})", label)
        if year_match is None or "meeting schedule" not in label.lower():
            continue
        year = int(year_match.group(1))
        for row in table.find_all("tr"):
            cell = row.find("td")
            if cell is None:
                continue
            span = _rba_span(year, cell.get_text(" ", strip=True))
            if span and span[1] >= today:
                found.append(span)
    found.sort(key=lambda item: item[1])
    return found[0] if found else None


def sydney_release_hkt(day: date, hour: int, minute: int) -> str:
    local = datetime(day.year, day.month, day.day, hour, minute, tzinfo=SYDNEY)
    hkt = local.astimezone(HKT)
    return f"{hkt.day} {hkt.strftime('%b')} {hkt.year} {hkt.strftime('%H:%M')} HKT"


def parse_lpr_article(html: str) -> tuple[date | None, float | None, float | None]:
    text = BeautifulSoup(html, "lxml").get_text(" ", strip=True)
    dated = re.search(r"(20\d{2})年(\d{1,2})月(\d{1,2})日", text)
    day = None
    if dated:
        try:
            day = date(int(dated.group(1)), int(dated.group(2)), int(dated.group(3)))
        except ValueError:
            day = None
    one = re.search(r"1年期LPR为\s*([0-9]+(?:\.[0-9]+)?)\s*%", text)
    five = re.search(r"5年期以上LPR为\s*([0-9]+(?:\.[0-9]+)?)\s*%", text)
    return day, num(one.group(1)) if one else None, num(five.group(1)) if five else None


def lpr_announcement_paths(html: str) -> list[str]:
    soup = BeautifulSoup(html, "lxml")
    paths: list[str] = []
    for anchor in soup.find_all("a", href=True):
        title = anchor.get("title") or anchor.get_text(" ", strip=True)
        if "LPR" in title and "公告" in title:
            paths.append(anchor["href"])
    return paths


def _boj_span(year: int, cell: str) -> tuple[date, date] | None:
    match = re.match(r"([A-Za-z]+)\.?\s+(\d{1,2})", cell.strip())
    if not match:
        return None
    month = _MONTHS.get(match.group(1)[:3].lower())
    if month is None:
        return None
    start_day = int(match.group(2))
    second = re.search(r",\s*(\d{1,2})\s*\(", cell)
    end_day = int(second.group(1)) if second else start_day
    try:
        return date(year, month, start_day), date(year, month, end_day)
    except ValueError:
        return None


def parse_boj_calendar(html: str, today: date) -> tuple[date, date] | None:
    soup = BeautifulSoup(html, "lxml")
    found: list[tuple[date, date]] = []
    for heading in soup.find_all("h2"):
        year_match = re.search(r"(20\d{2})", heading.get_text(" ", strip=True))
        if not year_match:
            continue
        year = int(year_match.group(1))
        table = heading.find_next("table")
        if table is None:
            continue
        for row in table.find_all("tr"):
            cell = row.find("td")
            if cell is None:
                continue
            span = _boj_span(year, cell.get_text(" ", strip=True))
            if span and span[1] >= today:
                found.append(span)
    found.sort(key=lambda item: item[1])
    return found[0] if found else None


def parse_bok_series(html: str) -> tuple[date, float, date | None, float | None] | None:
    """Use the chart array whose last point is the latest. The page also keeps older copies in comments."""
    chunks = re.findall(r"chartObj2_s\s*=\s*(\[\[.*?\]\])", html, re.DOTALL)
    best: list[tuple[date, float]] | None = None
    for chunk in chunks:
        points = re.findall(r'\[\s*"(\d{4}/\d{2}/\d{2})[^"]*"\s*,\s*([0-9.]+)\s*\]', chunk)
        parsed: list[tuple[date, float]] = []
        for raw_day, raw_rate in points:
            rate = num(raw_rate)
            if rate is None:
                continue
            year, month, day = (int(part) for part in raw_day.split("/"))
            try:
                parsed.append((date(year, month, day), rate))
            except ValueError:
                continue
        if parsed and (best is None or parsed[-1][0] > best[-1][0]):
            best = parsed
    if not best:
        return None
    last_day, last_rate = best[-1]
    prev = best[-2] if len(best) > 1 else None
    return last_day, last_rate, (prev[0] if prev else None), (prev[1] if prev else None)


def parse_bok_meetings(html: str) -> list[date]:
    selected = re.search(r'<option value="(20\d{2})" selected', html)
    heading = re.search(r"<h3>\s*(20\d{2})년\s*</h3>", html)
    year_text = (selected or heading).group(1) if (selected or heading) else None
    if year_text is None:
        return []
    year = int(year_text)
    found: list[date] = []
    for month, day in re.findall(r'<th scope="row">(\d{2})월\s*(\d{1,2})일', html):
        try:
            found.append(date(year, int(month), int(day)))
        except ValueError:
            continue
    return found


def mas_statement_path(html: str) -> str | None:
    soup = BeautifulSoup(html, "lxml")
    paths = []
    for anchor in soup.find_all("a", href=True):
        href = anchor["href"]
        if "/news/monetary-policy-statements/20" in href and "glance" not in href:
            paths.append(href.split("?")[0])
    return paths[0] if paths else None


def parse_mas_statement(html: str) -> tuple[str | None, str | None]:
    soup = BeautifulSoup(html, "lxml")
    text = soup.get_text(" ", strip=True)
    published = re.search(r"Published Date:\s*(\d{1,2})\s+([A-Za-z]+)\s+(20\d{2})", text)
    as_of = None
    if published:
        as_of = f"{int(published.group(1))} {published.group(2)[:3]} {published.group(3)}"
    decision = None
    for para in soup.find_all("p"):
        raw = re.sub(r"\s+", " ", re.sub(r"^\d+\.\s*", "", para.get_text(" ", strip=True))).strip()
        raw = re.sub(r"\s+([.,])", r"\1", raw)
        if "MAS will" in raw and "policy band" in raw.lower():
            sentences = re.split(r"(?<=\.)\s+", raw)
            decision = " ".join(sentences[:2])
    return as_of, decision


def parse_mas_calendar(html: str) -> tuple[str, str] | None:
    soup = BeautifulSoup(html, "lxml")
    for item in soup.select(".mas-calendar__item"):
        title = item.select_one(".mas-calendar__title-text")
        if title is None or title.get_text(" ", strip=True) != "Monetary Policy Statement":
            continue
        when = item.select_one(".mas-calendar__date-text")
        desc = item.select_one(".mas-calendar__date-desc")
        if when is None:
            return None
        return when.get_text(" ", strip=True), (desc.get_text(" ", strip=True) if desc else "")
    return None


def _statement_day(path: str | None) -> str | None:
    match = re.search(r"monetary(20\d{2})(\d{2})(\d{2})a", path or "")
    if not match:
        return None
    try:
        return _fmt(date(int(match.group(1)), int(match.group(2)), int(match.group(3))))
    except ValueError:
        return None


def _fed_row(calendar_html: str | None, statement_html: str | None, statement_path: str | None, today: date) -> CentralBankRow:
    source = "Federal Reserve FOMC calendar and the latest linked policy statement"
    if not calendar_html:
        return _unavailable("fed", "Federal Reserve", "Federal funds target range", source, "The FOMC calendar did not respond.")
    window, _path = parse_fomc_calendar(calendar_html, today)
    bounds = parse_fed_statement(statement_html) if statement_html else None
    rate_text = None
    as_of = _statement_day(statement_path) if bounds else None
    note = None
    if bounds:
        rate_text = f"{_pct(bounds[0])}–{_pct(bounds[1])}"
    elif statement_html:
        note = "The latest FOMC statement did not include a target-range sentence."
    else:
        note = "No FOMC statement could be fetched, so the target range is blank."
    next_decision = None
    next_hkt = None
    if window:
        next_decision = _span(*window)
        next_hkt = next_decision
        extra = "Next date is the meeting window on the Board calendar. That page has no clock time, so it is not converted to HKT."
        note = f"{note} {extra}".strip() if note else extra
    else:
        extra = "The FOMC calendar had no meeting on or after today."
        note = f"{note} {extra}".strip() if note else extra
    return _row(
        "fed",
        "Federal Reserve",
        "Federal funds target range",
        rate_text=rate_text,
        as_of=as_of,
        next_decision=next_decision,
        next_hkt=next_hkt,
        source=source,
        note=note,
    )


def _ecb_row(rates_html: str | None, calendar_html: str | None, today: date) -> CentralBankRow:
    source = "ECB key interest rates page and the Governing Council calendar"
    if not rates_html and not calendar_html:
        return _unavailable("ecb", "ECB", "Deposit facility", source, "The ECB pages did not respond.")
    rate_text = None
    as_of = None
    notes: list[str] = []
    if rates_html:
        parsed = parse_ecb_rates(rates_html)
        if parsed:
            deposit, mro, marginal, when = parsed
            rate_text = _pct(deposit)
            as_of = when or None
            extras = []
            if mro is not None:
                extras.append(f"main refinancing {_pct(mro)}")
            if marginal is not None:
                extras.append(f"marginal lending {_pct(marginal)}")
            if extras:
                notes.append("Same ECB table: " + ", ".join(extras) + ".")
        else:
            notes.append("The key-rates table had no deposit-facility row.")
    else:
        notes.append("The ECB key-rates page did not respond.")
    next_decision = None
    if calendar_html:
        day = parse_ecb_calendar(calendar_html, today)
        if day:
            next_decision = _fmt(day)
            notes.append("Next date is day 2 of the monetary policy meeting on the ECB calendar. No clock time is published there.")
        else:
            notes.append("The ECB calendar had no upcoming monetary-policy meeting day.")
    else:
        notes.append("The ECB calendar did not respond.")
    return _row(
        "ecb",
        "ECB",
        "Deposit facility",
        rate_text=rate_text,
        as_of=as_of,
        next_decision=next_decision,
        next_hkt=next_decision,
        source=source,
        note=" ".join(notes) or None,
    )


def _boj_row(calendar_html: str | None, today: date) -> CentralBankRow:
    source = "Bank of Japan monetary-policy meeting schedule"
    note = (
        "The policy guideline is published as a PDF statement. This desk does not read that PDF, "
        "so the uncollateralized overnight call-rate target is blank."
    )
    if not calendar_html:
        return _unavailable("boj", "Bank of Japan", "Uncollateralized overnight call rate", source, note + " The meeting schedule did not respond.")
    window = parse_boj_calendar(calendar_html, today)
    next_decision = _span(*window) if window else None
    if window:
        note += " Next date is the MPM window on the English schedule. The page gives release times for the Outlook, opinions, and minutes, not a decision clock time."
    else:
        note += " The schedule had no MPM on or after today."
    return _row(
        "boj",
        "Bank of Japan",
        "Uncollateralized overnight call rate",
        next_decision=next_decision,
        next_hkt=next_decision,
        source=source,
        note=note,
    )


def _pboc_row(article_html: str | None, index_html: str | None) -> CentralBankRow:
    source = "PBOC LPR announcements (NIFC release carried on pbc.gov.cn)"
    if index_html is None:
        return _unavailable("pboc", "PBOC", "1-year loan prime rate", source, "The PBOC LPR page did not respond.")
    if not article_html:
        return _unavailable("pboc", "PBOC", "1-year loan prime rate", source, "The LPR index did not link an announcement that could be read.")
    day, one, five = parse_lpr_article(article_html)
    notes = ["The LPR page lists past releases. It says the print is valid until the next release and does not give that date."]
    rate_text = _pct(one) if one is not None else None
    if five is not None:
        notes.append(f"5-year-plus LPR on the same announcement: {_pct(five)}.")
    if one is None:
        notes.append("The latest announcement did not include a 1-year LPR.")
    return _row(
        "pboc",
        "PBOC",
        "1-year loan prime rate",
        rate_text=rate_text,
        as_of=_fmt(day) if day else None,
        source=source,
        note=" ".join(notes),
    )


def _rba_row(cash_html: str | None, schedule_html: str | None, today: date) -> CentralBankRow:
    source = "RBA cash-rate target table and the Monetary Policy Board schedule"
    if not cash_html and not schedule_html:
        return _unavailable("rba", "RBA", "Cash rate target", source, "The RBA pages did not respond.")
    rate_text = None
    as_of = None
    clock = None
    notes: list[str] = []
    if cash_html:
        parsed = parse_rba_cash(cash_html)
        if parsed:
            rate, effective, clock = parsed
            rate_text = _pct(rate)
            as_of = effective
        else:
            notes.append("The cash-rate table had no target.")
    else:
        notes.append("The cash-rate page did not respond.")
    next_decision = None
    next_hkt = None
    if schedule_html:
        window = parse_rba_schedule(schedule_html, today)
        if window:
            start, end = window
            next_decision = _fmt(end)
            if clock:
                next_hkt = sydney_release_hkt(end, clock[0] + 12 if clock[0] < 12 else clock[0], clock[1])
                notes.append(
                    f"Board meeting {_span(start, end)}. The cash-rate page says the media release is at "
                    f"{clock[0]}.{clock[1]:02d} pm; that time is read as Australia/Sydney and shown in HKT."
                )
            else:
                next_hkt = _span(start, end)
                notes.append(f"Board meeting {_span(start, end)}. The cash-rate page did not state a release time.")
        else:
            notes.append("The board schedule had no Monetary Policy Board meeting on or after today.")
    else:
        notes.append("The board schedule did not respond.")
    return _row(
        "rba",
        "RBA",
        "Cash rate target",
        rate_text=rate_text,
        as_of=as_of,
        next_decision=next_decision,
        next_hkt=next_hkt,
        source=source,
        note=" ".join(notes) or None,
    )


def _rbnz_row() -> CentralBankRow:
    return _unavailable(
        "rbnz",
        "RBNZ",
        "Official cash rate",
        "RBNZ website",
        "The RBNZ site did not respond, so the official cash rate and the next decision date are blank.",
    )


def _bok_row(series_html: str | None, meetings: list[date], today: date, calendar_fetched: bool) -> CentralBankRow:
    source = "Bank of Korea base-rate chart and the monetary-policy meeting schedule"
    if not series_html and not calendar_fetched:
        return _unavailable("bok", "Bank of Korea", "Base rate", source, "The Bank of Korea pages did not respond.")
    rate_text = None
    as_of = None
    notes: list[str] = []
    if series_html:
        parsed = parse_bok_series(series_html)
        if parsed:
            last_day, rate, prev_day, prev_rate = parsed
            rate_text = _pct(rate)
            if prev_day and prev_rate is not None and prev_rate == rate:
                as_of = _fmt(prev_day)
                notes.append(f"The chart's latest point, {_fmt(last_day)}, is unchanged from this print.")
            else:
                as_of = _fmt(last_day)
                if prev_day and prev_rate is not None:
                    notes.append(f"Previous chart point was {_pct(prev_rate)} on {_fmt(prev_day)}.")
        else:
            notes.append("The base-rate chart had no points.")
    else:
        notes.append("The base-rate page did not respond.")
    upcoming = sorted(day for day in meetings if day >= today)
    next_decision = _fmt(upcoming[0]) if upcoming else None
    if upcoming:
        notes.append("Next date is the next meeting day on the Bank of Korea schedule. No clock time is published there.")
    elif calendar_fetched:
        notes.append("The meeting schedule that was fetched has no date on or after today.")
    else:
        notes.append("The meeting schedule did not respond.")
    return _row(
        "bok",
        "Bank of Korea",
        "Base rate",
        rate_text=rate_text,
        as_of=as_of,
        next_decision=next_decision,
        next_hkt=next_decision,
        source=source,
        note=" ".join(notes) or None,
    )


def _mas_row(statement_html: str | None, calendar_html: str | None, landing_ok: bool) -> CentralBankRow:
    source = "MAS monetary policy statement and the advance release calendar"
    if not landing_ok and not statement_html and not calendar_html:
        return _unavailable("mas", "MAS", "S$NEER policy band", source, "The MAS pages did not respond.")
    as_of = None
    notes = ["MAS does not publish a policy interest rate. Policy is the S$NEER band."]
    if statement_html:
        published, decision = parse_mas_statement(statement_html)
        as_of = published
        if decision:
            notes.append(decision)
        else:
            notes.append("The linked statement did not include an S$NEER band decision sentence.")
    elif landing_ok:
        notes.append("The monetary-policy page did not link a statement that could be read.")
    else:
        notes.append("The monetary-policy page did not respond.")
    next_decision = None
    if calendar_html:
        upcoming = parse_mas_calendar(calendar_html)
        if upcoming:
            when, desc = upcoming
            next_decision = when
            detail = f" ({desc})" if desc else ""
            notes.append(
                f"Next line on the advance release calendar is {when}{detail}. "
                "NLT means no later than. No clock time is published, so the date is not converted to HKT."
            )
        else:
            notes.append("The advance release calendar had no Monetary Policy Statement row.")
    else:
        notes.append("The advance release calendar did not respond.")
    return _row(
        "mas",
        "MAS",
        "S$NEER policy band",
        as_of=as_of,
        next_decision=next_decision,
        next_hkt=next_decision,
        source=source,
        note=" ".join(notes),
    )


async def _get(client: httpx.AsyncClient, url: str) -> str | None:
    try:
        response = await client.get(url)
        response.raise_for_status()
        return response.text
    except Exception as exc:
        log.info("central bank %s: %s", url, exc)
        return None


async def fetch_central_banks(today: date | None = None) -> CentralBankBoard:
    day = today or datetime.now(HKT).date()
    timeout = httpx.Timeout(16.0, connect=5.0)
    headers = {"User-Agent": UA, "Accept": "text/html,application/xhtml+xml"}
    async with httpx.AsyncClient(timeout=timeout, follow_redirects=True, headers=headers) as client:
        (
            fomc,
            ecb_rates,
            ecb_cal,
            rba_cash,
            rba_sched,
            boj,
            pboc_index,
            bok_series,
            bok_this,
            bok_next,
            mas_home,
            mas_cal,
        ) = await asyncio.gather(
            _get(client, "https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm"),
            _get(client, "https://www.ecb.europa.eu/stats/policy_and_exchange_rates/key_ecb_interest_rates/html/index.en.html"),
            _get(client, "https://www.ecb.europa.eu/press/calendars/mgcgc/html/index.en.html"),
            _get(client, "https://www.rba.gov.au/statistics/cash-rate/"),
            _get(client, "https://www.rba.gov.au/schedules-events/board-meeting-schedules.html"),
            _get(client, "https://www.boj.or.jp/en/mopo/mpmsche_minu/index.htm"),
            _get(client, "http://www.pbc.gov.cn/zhengcehuobisi/125207/125213/125440/3876551/index.html"),
            _get(client, "https://www.bok.or.kr/portal/singl/baseRate/list.do?dataSeCd=01&menuNo=200643"),
            _get(client, f"https://www.bok.or.kr/portal/singl/crncyPolicyDrcMtg/listYear.do?mtgSe=A&menuNo=200755&pYear={day.year}"),
            _get(client, f"https://www.bok.or.kr/portal/singl/crncyPolicyDrcMtg/listYear.do?mtgSe=A&menuNo=200755&pYear={day.year + 1}"),
            _get(client, "https://www.mas.gov.sg/monetary-policy"),
            _get(client, "https://www.mas.gov.sg/monetary-policy/advance-release-calendar"),
        )
        statement_html = None
        statement_path = None
        if fomc:
            _window, statement_path = parse_fomc_calendar(fomc, day)
            if statement_path:
                url = statement_path if statement_path.startswith("http") else "https://www.federalreserve.gov" + statement_path
                statement_html = await _get(client, url)
        lpr_html = None
        if pboc_index:
            paths = lpr_announcement_paths(pboc_index)
            if paths:
                path = paths[0]
                url = path if path.startswith("http") else "http://www.pbc.gov.cn" + path
                lpr_html = await _get(client, url)
        mas_statement = None
        if mas_home:
            path = mas_statement_path(mas_home)
            if path:
                url = path if path.startswith("http") else "https://www.mas.gov.sg" + path
                mas_statement = await _get(client, url)
    meetings: list[date] = []
    if bok_this:
        meetings.extend(parse_bok_meetings(bok_this))
    if bok_next:
        meetings.extend(parse_bok_meetings(bok_next))
    rows = [
        _fed_row(fomc, statement_html, statement_path, day),
        _ecb_row(ecb_rates, ecb_cal, day),
        _boj_row(boj, day),
        _pboc_row(lpr_html, pboc_index),
        _rba_row(rba_cash, rba_sched, day),
        _rbnz_row(),
        _bok_row(bok_series, meetings, day, bok_this is not None or bok_next is not None),
        _mas_row(mas_statement, mas_cal, mas_home is not None),
    ]
    return CentralBankBoard(rows=rows, note=NOTE)


def empty_central_banks(reason: str) -> CentralBankBoard:
    banks = [
        ("fed", "Federal Reserve", "Federal funds target range", "Federal Reserve"),
        ("ecb", "ECB", "Deposit facility", "ECB"),
        ("boj", "Bank of Japan", "Uncollateralized overnight call rate", "Bank of Japan"),
        ("pboc", "PBOC", "1-year loan prime rate", "PBOC"),
        ("rba", "RBA", "Cash rate target", "RBA"),
        ("rbnz", "RBNZ", "Official cash rate", "RBNZ"),
        ("bok", "Bank of Korea", "Base rate", "Bank of Korea"),
        ("mas", "MAS", "S$NEER policy band", "MAS"),
    ]
    return CentralBankBoard(
        rows=[_unavailable(bank_id, bank, label, source, reason) for bank_id, bank, label, source in banks],
        note=NOTE,
    )
