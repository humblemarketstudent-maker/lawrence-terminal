"""FRED public CSV (or the keyed API) and the world-monitor / calendar boards."""

from __future__ import annotations

import csv
import io
import logging
from datetime import date, timedelta

import httpx

from app.schemas import EcoBoard, EcoEvent, EcoSeries, MacroPoint, Quote, WeiBoard, YieldPoint
from app.util import iso, utcnow

log = logging.getLogger(__name__)

CURVE = [
    ("DGS3MO", "US 3M", 0.25),
    ("DGS2", "US 2Y", 2.0),
    ("DGS5", "US 5Y", 5.0),
    ("DGS10", "US 10Y", 10.0),
    ("DGS30", "US 30Y", 30.0),
]
FRED_SERIES = [series for series, _, _ in CURVE] + ["T10Y2Y", "FEDFUNDS", "CPIAUCSL", "UNRATE", "PAYEMS"]
UA = "APEX Terminal research@apex-terminal.local"


def _rows(raw: list | None) -> list[tuple[str, float]]:
    rows: list[tuple[str, float]] = []
    for item in raw or []:
        if not item or len(item) < 2 or item[1] is None:
            continue
        try:
            rows.append((str(item[0]), float(item[1])))
        except (TypeError, ValueError):
            continue
    return rows


def _last_pair(rows: list[tuple[str, float]]) -> tuple[float | None, float | None]:
    if not rows:
        return None, None
    if len(rows) == 1:
        return rows[-1][1], None
    return rows[-1][1], rows[-2][1]


def _spark(rows: list[tuple[str, float]], count: int = 48) -> list[float]:
    return [value for _, value in rows[-count:]]


def _bp(last: float | None, prev: float | None) -> float | None:
    if last is None or prev is None:
        return None
    return (last - prev) * 100.0


async def fetch_fred(api_key: str | None) -> dict[str, list[list]]:
    out: dict[str, list[list]] = {}
    async with httpx.AsyncClient(timeout=httpx.Timeout(12.0, connect=4.0), follow_redirects=True, headers={"User-Agent": UA}) as client:
        for series in FRED_SERIES:
            try:
                if api_key:
                    url = "https://api.stlouisfed.org/fred/series/observations"
                    response = await client.get(
                        url,
                        params={"series_id": series, "api_key": api_key, "file_type": "json", "sort_order": "asc"},
                    )
                    response.raise_for_status()
                    rows = []
                    for obs in response.json().get("observations", []):
                        raw = obs.get("value")
                        if raw in (None, "."):
                            continue
                        rows.append([obs.get("date"), float(raw)])
                else:
                    response = await client.get(f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={series}")
                    response.raise_for_status()
                    rows = []
                    reader = csv.DictReader(io.StringIO(response.text))
                    for record in reader:
                        date_key = record.get("observation_date") or record.get("DATE")
                        value = None
                        for key, raw in record.items():
                            if key and key.lower() not in {"observation_date", "date"} and raw and raw != ".":
                                value = float(raw)
                        if date_key and value is not None:
                            rows.append([date_key, value])
                if rows:
                    out[series] = rows[-800:]
            except Exception as exc:
                log.warning("fred %s failed: %s", series, exc)
    return out


def build_wei(quotes: dict[str, Quote], fred: dict[str, list], sample_macro: bool) -> WeiBoard:
    points: list[MacroPoint] = []
    for quote in quotes.values():
        if quote.symbol == "^TNX":
            continue
        points.append(
            MacroPoint(
                id=quote.symbol,
                symbol=quote.symbol,
                name=quote.name,
                group=_group(quote.assetClass),
                value=quote.price,
                change=quote.change,
                changePct=quote.changePct,
                unit="%" if quote.assetClass == "rate" else "px",
                spark=quote.sparkline[-32:],
                sample=quote.sample,
            )
        )
    curve: list[YieldPoint] = []
    for series, name, years in CURVE:
        rows = _rows(fred.get(series))
        last, prev = _last_pair(rows)
        points.append(
            MacroPoint(
                id=series,
                name=name,
                group="rate",
                value=last,
                changeBp=_bp(last, prev),
                unit="%",
                spark=_spark(rows, 64),
                sample=sample_macro,
            )
        )
        curve.append(YieldPoint(tenor=name, years=years, value=last))
    spread_rows = _rows(fred.get("T10Y2Y"))
    spread, spread_prev = _last_pair(spread_rows)
    return WeiBoard(points=points, curve=curve, spread2s10s=spread, spreadChangeBp=_bp(spread, spread_prev))


def _group(asset: str) -> str:
    if asset in {"equity", "index", "etf"}:
        return "equity"
    if asset in {"fx", "commodity", "crypto", "rate"}:
        return asset
    return "equity"


def _cpi_yoy(rows: list[tuple[str, float]]) -> tuple[float | None, float | None]:
    if len(rows) < 14:
        return None, None
    latest = rows[-1][1] / rows[-13][1] - 1
    prior = rows[-2][1] / rows[-14][1] - 1
    return latest * 100.0, prior * 100.0


def _cpi_spark(rows: list[tuple[str, float]]) -> list[float]:
    values = []
    for index in range(13, len(rows)):
        base = rows[index - 12][1]
        if base:
            values.append((rows[index][1] / base - 1) * 100.0)
    return values[-36:]


def _nfp(rows: list[tuple[str, float]]) -> tuple[float | None, float | None]:
    if len(rows) < 3:
        return None, None
    return rows[-1][1] - rows[-2][1], rows[-2][1] - rows[-3][1]


def _business_day(day: date) -> date:
    while day.weekday() >= 5:
        day += timedelta(days=1)
    return day


def _first_weekday(year: int, month: int, weekday: int) -> date:
    day = date(year, month, 1)
    while day.weekday() != weekday:
        day += timedelta(days=1)
    return day


def _nth_weekday(year: int, month: int, weekday: int, n: int) -> date:
    return _first_weekday(year, month, weekday) + timedelta(days=7 * (n - 1))


def _last_weekday(year: int, month: int, weekday: int) -> date:
    day = date(year + 1, 1, 1) - timedelta(days=1) if month == 12 else date(year, month + 1, 1) - timedelta(days=1)
    while day.weekday() != weekday:
        day -= timedelta(days=1)
    return day


def _observed_fixed_holiday(year: int, month: int, day: int) -> date:
    raw = date(year, month, day)
    if raw.weekday() == 5:
        return raw - timedelta(days=1)
    if raw.weekday() == 6:
        return raw + timedelta(days=1)
    return raw


def _us_federal_holidays(year: int) -> set[date]:
    """Observed US federal holidays. Saturday holidays move to Friday; Sunday to Monday."""
    holidays = {
        _observed_fixed_holiday(year, 1, 1),
        _nth_weekday(year, 1, 0, 3),  # Birthday of Martin Luther King, Jr.
        _nth_weekday(year, 2, 0, 3),  # Washington's Birthday
        _last_weekday(year, 5, 0),  # Memorial Day
        _observed_fixed_holiday(year, 6, 19),
        _observed_fixed_holiday(year, 7, 4),
        _first_weekday(year, 9, 0),  # Labor Day
        _nth_weekday(year, 10, 0, 2),  # Columbus Day
        _observed_fixed_holiday(year, 11, 11),
        _nth_weekday(year, 11, 3, 4),  # Thanksgiving
        _observed_fixed_holiday(year, 12, 25),
    }
    # New Year's Day on Saturday is observed on Friday, December 31 of the prior year.
    next_new_year = _observed_fixed_holiday(year + 1, 1, 1)
    if next_new_year.year == year:
        holidays.add(next_new_year)
    return holidays


def _shift_month(day: date, months: int) -> date:
    month_index = day.month - 1 + months
    year = day.year + month_index // 12
    month = month_index % 12 + 1
    return date(year, month, 1)


# Official BLS release dates, keyed by the calendar month of the release.
# Employment Situation: https://www.bls.gov/schedule/news_release/empsit.htm
# CPI: https://www.bls.gov/schedule/news_release/cpi.htm
# 2026 jobs dates include the February 11 revision after the lapse in appropriations.
_NFP_RELEASES: dict[tuple[int, int], date] = {
    (2026, 1): date(2026, 1, 9),
    (2026, 2): date(2026, 2, 11),
    (2026, 3): date(2026, 3, 6),
    (2026, 4): date(2026, 4, 3),
    (2026, 5): date(2026, 5, 8),
    (2026, 6): date(2026, 6, 5),
    (2026, 7): date(2026, 7, 2),
    (2026, 8): date(2026, 8, 7),
    (2026, 9): date(2026, 9, 4),
    (2026, 10): date(2026, 10, 2),
    (2026, 11): date(2026, 11, 6),
    (2026, 12): date(2026, 12, 4),
    (2027, 1): date(2027, 1, 8),
    (2027, 2): date(2027, 2, 5),
    (2027, 3): date(2027, 3, 5),
    (2027, 4): date(2027, 4, 2),
    (2027, 5): date(2027, 5, 7),
    (2027, 6): date(2027, 6, 4),
    (2027, 7): date(2027, 7, 2),
    (2027, 8): date(2027, 8, 6),
    (2027, 9): date(2027, 9, 3),
    (2027, 10): date(2027, 10, 8),
    (2027, 11): date(2027, 11, 5),
    (2027, 12): date(2027, 12, 3),
}
_CPI_RELEASES: dict[tuple[int, int], date] = {
    (2026, 1): date(2026, 1, 13),
    (2026, 2): date(2026, 2, 13),
    (2026, 3): date(2026, 3, 11),
    (2026, 4): date(2026, 4, 10),
    (2026, 5): date(2026, 5, 12),
    (2026, 6): date(2026, 6, 10),
    (2026, 7): date(2026, 7, 14),
    (2026, 8): date(2026, 8, 12),
    (2026, 9): date(2026, 9, 11),
    (2026, 10): date(2026, 10, 14),
    (2026, 11): date(2026, 11, 10),
    (2026, 12): date(2026, 12, 10),
    (2027, 1): date(2027, 1, 13),
    (2027, 2): date(2027, 2, 11),
    (2027, 3): date(2027, 3, 10),
    (2027, 4): date(2027, 4, 13),
    (2027, 5): date(2027, 5, 12),
    (2027, 6): date(2027, 6, 10),
    (2027, 7): date(2027, 7, 14),
    (2027, 8): date(2027, 8, 11),
    (2027, 9): date(2027, 9, 14),
    (2027, 10): date(2027, 10, 14),
    (2027, 11): date(2027, 11, 10),
    (2027, 12): date(2027, 12, 10),
}


def _reference_week_end(year: int, month: int) -> date:
    """Saturday of the Sunday–Saturday week that includes the 12th."""
    twelfth = date(year, month, 12)
    return twelfth + timedelta(days=(5 - twelfth.weekday()) % 7)


def _third_friday_after(day: date) -> date:
    days_until_friday = (4 - day.weekday()) % 7
    if days_until_friday == 0:
        days_until_friday = 7
    return day + timedelta(days=days_until_friday + 14)


def _employment_situation_rule(year: int, month: int) -> date:
    """BLS rule: third Friday after the reference week, skipping federal holidays."""
    previous = _shift_month(date(year, month, 1), -1)
    day = _third_friday_after(_reference_week_end(previous.year, previous.month))
    holidays = _us_federal_holidays(day.year) | _us_federal_holidays(day.year - 1) | _us_federal_holidays(day.year + 1)
    while day.weekday() >= 5 or day in holidays:
        day += timedelta(days=7 if day.weekday() == 4 else 1)
    return day


def nfp_release_date(year: int, month: int) -> date:
    """Employment Situation release in this calendar month."""
    official = _NFP_RELEASES.get((year, month))
    if official:
        return official
    return _employment_situation_rule(year, month)


def cpi_release_date(year: int, month: int) -> date:
    """CPI release in this calendar month. Unpublished months keep the prior desk approximation."""
    official = _CPI_RELEASES.get((year, month))
    if official:
        return official
    return _business_day(date(year, month, 12))


def _sample_consensus(actual: float | None, digits: int = 1) -> float | None:
    if actual is None:
        return None
    # A stable, obviously synthetic survey print sitting a tenth away from the actual.
    bumped = actual + (0.1 if actual >= 0 else -0.1)
    return round(bumped, digits)


def build_eco(
    fred: dict[str, list],
    sample_macro: bool,
    asia_events: list[EcoEvent] | None = None,
    asia_note: str | None = None,
) -> EcoBoard:
    today = utcnow().date()
    cpi_rows = _rows(fred.get("CPIAUCSL"))
    un_rows = _rows(fred.get("UNRATE"))
    pay_rows = _rows(fred.get("PAYEMS"))
    ff_rows = _rows(fred.get("FEDFUNDS"))
    spread_rows = _rows(fred.get("T10Y2Y"))
    cpi, cpi_prior = _cpi_yoy(cpi_rows)
    unemp, unemp_prior = _last_pair(un_rows)
    nfp, nfp_prior = _nfp(pay_rows)
    funds, funds_prior = _last_pair(ff_rows)

    events: list[EcoEvent] = []

    def add(event_id: str, when: date, clock: str, region: str, title: str, category: str, importance: str, actual, prior, unit: str, digits: int, actual_sample: bool, area: str = "US"):
        consensus = _sample_consensus(actual if actual is not None else prior, digits)
        events.append(
            EcoEvent(
                id=event_id,
                date=when.isoformat(),
                time=clock,
                region=region,
                event=title,
                category=category,  # type: ignore[arg-type]
                importance=importance,  # type: ignore[arg-type]
                consensus=consensus,
                actual=actual,
                prior=prior,
                unit=unit,
                consensusSample=consensus is not None,
                actualSample=actual_sample and actual is not None,
                area=area,  # type: ignore[arg-type]
                source="Desk calendar",
            )
        )

    # Most recent standard release dates, walking back until they are in the past.
    nfp_date = _first_weekday(today.year, today.month, 4)
    if nfp_date > today:
        previous = _shift_month(today, -1)
        nfp_date = _first_weekday(previous.year, previous.month, 4)
    cpi_date = _business_day(date(today.year, today.month, 12))
    if cpi_date > today:
        previous = _shift_month(today, -1)
        cpi_date = _business_day(date(previous.year, previous.month, 12))
    un_date = _first_weekday(today.year, today.month, 4)
    if un_date > today:
        previous = _shift_month(today, -1)
        un_date = _first_weekday(previous.year, previous.month, 4)
    fomc = _third_wednesday(today)
    if fomc > today:
        fomc = _third_wednesday(_shift_month(today, -1))

    add("cpi-last", cpi_date, "08:30", "US", "CPI YoY", "CPI", "high", cpi, cpi_prior, "%", 1, sample_macro)
    add("nfp-last", nfp_date, "08:30", "US", "Nonfarm payrolls", "LABOR", "high", nfp, nfp_prior, "k", 0, sample_macro)
    add("un-last", un_date, "08:30", "US", "Unemployment rate", "LABOR", "high", unemp, unemp_prior, "%", 1, sample_macro)
    add("ff-last", fomc, "14:00", "US", "Fed funds rate", "RATES", "high", funds, funds_prior, "%", 2, sample_macro)

    next_month = _shift_month(today, 1)
    add("cpi-next", cpi_release_date(next_month.year, next_month.month), "08:30", "US", "CPI YoY", "CPI", "high", None, cpi, "%", 1, False)
    add("nfp-next", nfp_release_date(next_month.year, next_month.month), "08:30", "US", "Nonfarm payrolls", "LABOR", "high", None, nfp, "k", 0, False)
    add("fomc-next", _third_wednesday(next_month if _third_wednesday(today) <= today else today), "14:00", "US", "FOMC rate decision", "RATES", "high", None, funds, "%", 2, False)
    pmi_day = _business_day(date(next_month.year, next_month.month, 1))
    add("pmi-next", pmi_day, "10:00", "US", "ISM manufacturing PMI", "PMI", "medium", None, None, "idx", 1, False)
    # Give the PMI row a sample consensus even without an actual, near a neutral 50 handle.
    events[-1].consensus = 50.2
    events[-1].consensusSample = True
    ecb = _business_day(date(next_month.year, next_month.month, 18))
    add("ecb-next", ecb, "08:15", "EA", "ECB rate decision", "RATES", "high", None, None, "%", 2, False, area="EA")
    events[-1].consensus = 2.15
    events[-1].consensusSample = True

    if asia_events:
        events.extend(asia_events)
    events.sort(key=lambda item: (item.date, item.time, item.event))
    series = [
        EcoSeries(id="cpi", name="CPI YoY", value=cpi, unit="%", change=(cpi - cpi_prior) if cpi is not None and cpi_prior is not None else None, spark=_cpi_spark(cpi_rows)),
        EcoSeries(id="unrate", name="Unemployment", value=unemp, unit="%", change=(unemp - unemp_prior) if unemp is not None and unemp_prior is not None else None, spark=_spark(un_rows, 36)),
        EcoSeries(id="nfp", name="Payrolls change", value=nfp, unit="k", change=(nfp - nfp_prior) if nfp is not None and nfp_prior is not None else None, spark=[pay_rows[i][1] - pay_rows[i - 1][1] for i in range(max(1, len(pay_rows) - 24), len(pay_rows))]),
        EcoSeries(id="ff", name="Fed funds", value=funds, unit="%", change=(funds - funds_prior) if funds is not None and funds_prior is not None else None, spark=_spark(ff_rows, 36)),
        EcoSeries(id="spread", name="2s10s", value=_last_pair(spread_rows)[0], unit="%", change=None, spark=_spark(spread_rows, 64)),
    ]
    note = (
        "CPI, unemployment, nonfarm payrolls, fed funds, and Treasury yields use FRED public series when the feed responds. "
        "Consensus prints are desk samples for layout and surprise math — not a licensed economist survey — and are flagged in the table. "
        "Upcoming nonfarm payrolls and CPI dates follow the published BLS schedule. "
        "Other release dates follow the regular statistical calendar and can shift by a session."
    )
    if asia_note:
        note = f"{note} {asia_note}"
    return EcoBoard(events=events, series=series, note=note)


def _third_wednesday(day: date) -> date:
    first = date(day.year, day.month, 1)
    # weekday(): Monday=0 ... Wednesday=2
    offset = (2 - first.weekday()) % 7
    return first + timedelta(days=offset + 14)
