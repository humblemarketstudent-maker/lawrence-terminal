"""Dividends, earnings estimates, and analyst recommendations from public Yahoo data.

Missing fields stay null. Nothing here is filled in from a template.
"""

from __future__ import annotations

import logging
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from app.schemas import AnalystBoard, DividendBoard, DividendPrint, EarningsBoard, EstimateRow, RatingMix, ResearchBoard, SurpriseRow
from app.util import num

log = logging.getLogger(__name__)

HKT = ZoneInfo("Asia/Hong_Kong")

_PERIODS = (
    ("0q", "Current quarter"),
    ("+1q", "Next quarter"),
    ("0y", "Current year"),
    ("+1y", "Next year"),
)
_RATING_LABELS = {
    "0m": "Current",
    "-1m": "1 month ago",
    "-2m": "2 months ago",
    "-3m": "3 months ago",
}


def _yield_percent(value: object) -> float | None:
    number = num(value)
    if number is None:
        return None
    if abs(number) <= 0.25:
        return number * 100.0
    return number


def _growth_percent(value: object) -> float | None:
    number = num(value)
    if number is None:
        return None
    if abs(number) <= 2:
        return number * 100.0
    return number


def _whole(value: object) -> int | None:
    number = num(value)
    if number is None:
        return None
    return int(number)


def _unix_date(value: object) -> str | None:
    number = num(value)
    if number is None or number <= 0:
        return None
    if number > 10_000_000_000:
        number = number / 1000.0
    try:
        return datetime.fromtimestamp(number, timezone.utc).date().isoformat()
    except (OverflowError, OSError, ValueError):
        return None


def _as_date(value: object) -> str | None:
    if isinstance(value, list):
        for item in value:
            found = _as_date(item)
            if found:
                return found
        return None
    if isinstance(value, datetime):
        return value.date().isoformat()
    if isinstance(value, date):
        return value.isoformat()
    if value is None:
        return None
    text = str(value).strip()
    if not text or text in {"None", "NaT"}:
        return None
    return text[:10]


def _offset_label(moment: datetime) -> str:
    offset = moment.utcoffset() or timedelta(0)
    minutes = int(offset.total_seconds() // 60)
    sign = "+" if minutes >= 0 else "-"
    hours, mins = divmod(abs(minutes), 60)
    if mins == 0:
        return f"UTC{sign}{hours}"
    return f"UTC{sign}{hours}:{mins:02d}"


def _when(value: object) -> tuple[date | None, str | None, str | None]:
    """Source calendar date, Hong Kong clock, and the published clock when it differs."""
    moment: datetime | None = None
    if isinstance(value, datetime):
        moment = value
    elif isinstance(value, date):
        return value, None, None
    elif value is not None:
        text = str(value).strip()
        if text and text not in {"None", "NaT"}:
            try:
                moment = datetime.fromisoformat(text.replace("Z", "+00:00"))
            except ValueError:
                day = _as_date(text)
                if day is None:
                    return None, None, None
                return date.fromisoformat(day), None, None
    if moment is None:
        return None, None, None
    if moment.tzinfo is None:
        return moment.date(), None, None
    hong_kong = moment.astimezone(HKT)
    source_clock = moment.strftime("%H:%M")
    desk_clock = hong_kong.strftime("%H:%M")
    if hong_kong.date() != moment.date():
        desk_label = f"{hong_kong.date().isoformat()} {desk_clock} HKT"
    else:
        desk_label = f"{desk_clock} HKT"
    source_time = f"{source_clock} {_offset_label(moment)}"
    if source_clock == desk_clock and hong_kong.utcoffset() == moment.utcoffset():
        source_time = None
    return moment.date(), desk_label, source_time


def empty_research(symbol: str) -> ResearchBoard:
    return ResearchBoard(
        dividends=DividendBoard(symbol=symbol),
        earnings=EarningsBoard(symbol=symbol),
        analyst=AnalystBoard(symbol=symbol),
    )


def build_research(
    symbol: str,
    *,
    info: dict | None = None,
    dividends: list[tuple[str, float]] | None = None,
    calendar: dict | None = None,
    earnings: list[dict] | None = None,
    eps_estimates: dict[str, dict] | None = None,
    revenue_estimates: dict[str, dict] | None = None,
    ratings: list[dict] | None = None,
    targets: dict | None = None,
    today: date | None = None,
) -> ResearchBoard:
    info = info or {}
    calendar = calendar or {}
    targets = targets or {}
    prints = [(day, amount) for day, amount in (dividends or []) if day and num(amount) is not None]
    history = [
        DividendPrint(exDate=day, amount=float(amount))
        for day, amount in reversed(prints[-12:])
    ]
    trail = _yield_percent(info.get("trailingAnnualDividendYield"))
    if trail is None:
        trail = _yield_percent(info.get("dividendYield"))
    annual = num(info.get("dividendRate"))
    if annual is None:
        annual = num(info.get("trailingAnnualDividendRate"))
    last_amount = num(info.get("lastDividendValue"))
    if last_amount is None and prints:
        last_amount = float(prints[-1][1])
    ex_date = _unix_date(info.get("exDividendDate")) or _as_date(calendar.get("Ex-Dividend Date"))
    if ex_date is None and prints:
        ex_date = prints[-1][0]
    currency = info.get("currency") if isinstance(info.get("currency"), str) else None
    dividend_board = DividendBoard(
        symbol=symbol,
        currency=currency,
        yieldPct=trail,
        annualRate=annual,
        lastAmount=last_amount,
        lastExDate=ex_date,
        payDate=_as_date(calendar.get("Dividend Date")),
        history=history,
    )

    day = today or datetime.now(timezone.utc).date()
    upcoming: list[tuple[date, str | None, str | None]] = []
    surprises: list[SurpriseRow] = []
    for row in earnings or []:
        when, clock, source_clock = _when(row.get("when"))
        if when is None:
            continue
        actual = num(row.get("epsActual"))
        estimate = num(row.get("epsEstimate"))
        surprise = num(row.get("surprisePct"))
        if actual is not None or surprise is not None:
            surprises.append(
                SurpriseRow(
                    date=when.isoformat(),
                    epsEstimate=estimate,
                    epsActual=actual,
                    surprisePct=surprise,
                )
            )
        if when >= day:
            upcoming.append((when, clock, source_clock))
    upcoming.sort(key=lambda item: item[0])
    surprises.sort(key=lambda item: item.date, reverse=True)
    next_date = next_time = next_source = None
    if upcoming:
        next_date = upcoming[0][0].isoformat()
        next_time = upcoming[0][1]
        next_source = upcoming[0][2]
    elif _as_date(calendar.get("Earnings Date")):
        stamped = _as_date(calendar.get("Earnings Date"))
        if stamped and date.fromisoformat(stamped) >= day:
            next_date = stamped

    eps_estimates = eps_estimates or {}
    revenue_estimates = revenue_estimates or {}
    estimate_rows: list[EstimateRow] = []
    for key, label in _PERIODS:
        eps = eps_estimates.get(key) or {}
        revenue = revenue_estimates.get(key) or {}
        if not eps and not revenue:
            continue
        analysts = _whole(eps.get("numberOfAnalysts"))
        if analysts is None:
            analysts = _whole(revenue.get("numberOfAnalysts"))
        if currency is None and isinstance(eps.get("currency"), str):
            currency = eps["currency"]
        estimate_rows.append(
            EstimateRow(
                period=key,
                label=label,
                epsAvg=num(eps.get("avg")),
                epsLow=num(eps.get("low")),
                epsHigh=num(eps.get("high")),
                revenueAvg=num(revenue.get("avg")),
                growthPct=_growth_percent(eps.get("growth")),
                analysts=analysts,
            )
        )
    earnings_board = EarningsBoard(
        symbol=symbol,
        currency=currency,
        nextDate=next_date,
        nextTime=next_time,
        nextSourceTime=next_source,
        estimates=estimate_rows,
        surprises=surprises[:8],
    )

    consensus = info.get("recommendationKey")
    if isinstance(consensus, str) and consensus.strip():
        consensus = consensus.replace("_", " ").upper()
    else:
        consensus = None
    low = num(targets.get("low"))
    high = num(targets.get("high"))
    mean = num(targets.get("mean"))
    median = num(targets.get("median"))
    if low is None:
        low = num(info.get("targetLowPrice"))
    if high is None:
        high = num(info.get("targetHighPrice"))
    if mean is None:
        mean = num(info.get("targetMeanPrice"))
    if median is None:
        median = num(info.get("targetMedianPrice"))
    mixes: list[RatingMix] = []
    for row in ratings or []:
        period = str(row.get("period") or "").strip()
        if not period:
            continue
        mixes.append(
            RatingMix(
                period=period,
                label=_RATING_LABELS.get(period, period),
                strongBuy=_whole(row.get("strongBuy")),
                buy=_whole(row.get("buy")),
                hold=_whole(row.get("hold")),
                sell=_whole(row.get("sell")),
                strongSell=_whole(row.get("strongSell")),
            )
        )
    analyst_board = AnalystBoard(
        symbol=symbol,
        currency=currency,
        consensus=consensus,
        meanScore=num(info.get("recommendationMean")),
        analysts=_whole(info.get("numberOfAnalystOpinions")),
        targetLow=low,
        targetMean=mean,
        targetMedian=median,
        targetHigh=high,
        ratings=mixes,
    )
    return ResearchBoard(dividends=dividend_board, earnings=earnings_board, analyst=analyst_board)


def _frame_map(frame, fields: tuple[str, ...]) -> dict[str, dict]:
    if frame is None or getattr(frame, "empty", True):
        return {}
    found: dict[str, dict] = {}
    try:
        pairs = frame.iterrows()
    except Exception:
        return {}
    for key, row in pairs:
        found[str(key)] = {name: num(row.get(name)) for name in fields}
        currency = row.get("currency") if hasattr(row, "get") else None
        if isinstance(currency, str):
            found[str(key)]["currency"] = currency
    return found


def _dividend_pairs(series) -> list[tuple[str, float]]:
    if series is None:
        return []
    try:
        pairs = list(series.items())
    except Exception:
        return []
    rows: list[tuple[str, float]] = []
    for idx, amount in pairs:
        number = num(amount)
        day, _clock, _source = _when(idx)
        if number is None or day is None:
            continue
        rows.append((day.isoformat(), float(number)))
    return rows


def _earnings_rows(frame) -> list[dict]:
    if frame is None or getattr(frame, "empty", True):
        return []
    rows: list[dict] = []
    try:
        pairs = list(frame.iterrows())
    except Exception:
        return []
    for idx, row in pairs:
        rows.append(
            {
                "when": idx,
                "epsEstimate": num(row.get("EPS Estimate")),
                "epsActual": num(row.get("Reported EPS")),
                "surprisePct": num(row.get("Surprise(%)")),
            }
        )
    return rows


def _rating_rows(frame) -> list[dict]:
    if frame is None or getattr(frame, "empty", True):
        return []
    rows: list[dict] = []
    try:
        records = frame.to_dict(orient="records")
    except Exception:
        return []
    for record in records:
        if not isinstance(record, dict):
            continue
        rows.append(
            {
                "period": record.get("period"),
                "strongBuy": record.get("strongBuy"),
                "buy": record.get("buy"),
                "hold": record.get("hold"),
                "sell": record.get("sell"),
                "strongSell": record.get("strongSell"),
            }
        )
    return rows


def download_research(symbol: str) -> ResearchBoard:
    """One Yahoo ticker. A failed block leaves that block empty."""
    import yfinance as yf

    ticker = yf.Ticker(symbol)
    try:
        info = ticker.info or {}
    except Exception as exc:
        log.info("research info %s: %s", symbol, exc)
        info = {}
    if not isinstance(info, dict):
        info = {}
    try:
        dividends = _dividend_pairs(ticker.dividends)
    except Exception as exc:
        log.info("research dividends %s: %s", symbol, exc)
        dividends = []
    try:
        calendar = ticker.calendar or {}
    except Exception as exc:
        log.info("research calendar %s: %s", symbol, exc)
        calendar = {}
    if not isinstance(calendar, dict):
        calendar = {}
    try:
        earnings = _earnings_rows(ticker.earnings_dates)
    except Exception as exc:
        log.info("research earnings dates %s: %s", symbol, exc)
        earnings = []
    try:
        eps = _frame_map(ticker.earnings_estimate, ("avg", "low", "high", "numberOfAnalysts", "growth"))
    except Exception as exc:
        log.info("research eps estimate %s: %s", symbol, exc)
        eps = {}
    try:
        revenue = _frame_map(ticker.revenue_estimate, ("avg", "low", "high", "numberOfAnalysts"))
    except Exception as exc:
        log.info("research revenue estimate %s: %s", symbol, exc)
        revenue = {}
    try:
        ratings = _rating_rows(ticker.recommendations)
    except Exception as exc:
        log.info("research recommendations %s: %s", symbol, exc)
        ratings = []
    try:
        targets = ticker.analyst_price_targets or {}
    except Exception as exc:
        log.info("research targets %s: %s", symbol, exc)
        targets = {}
    if not isinstance(targets, dict):
        targets = {}
    return build_research(
        symbol,
        info=info,
        dividends=dividends,
        calendar=calendar,
        earnings=earnings,
        eps_estimates=eps,
        revenue_estimates=revenue,
        ratings=ratings,
        targets=targets,
    )
