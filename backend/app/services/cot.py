"""Weekly CFTC Commitment of Traders, futures only.

The current-week files have no header. Column names are the 2026 official
header, and a file is dropped when a row's field count does not match.
Contracts are the macro set that those files actually name. A name that is
absent stays blank.
"""

from __future__ import annotations

import asyncio
import csv
import io
import logging
import re
from dataclasses import dataclass

import httpx

from app.schemas import CotBoard, CotRow
from app.services.cot_columns import DISAGG_FIELDS, TFF_FIELDS

log = logging.getLogger(__name__)

UA = "APEX Terminal research@apex-terminal.local"
TFF_URL = "https://www.cftc.gov/dea/newcot/FinFutWk.txt"
DISAGG_URL = "https://www.cftc.gov/dea/newcot/f_disagg.txt"
TFF_SOURCE = "CFTC Traders in Financial Futures, futures only"
DISAGG_SOURCE = "CFTC Disaggregated Commitment of Traders, futures only"
NOTE = (
    "CFTC weekly futures-only reports. The date is the position date in the file, "
    "which is published later in the week, so the series is lagged. "
    "Net is long minus short in the named category and does not include spreads. "
    "Spreads are shown separately. Figures are contracts. A missing name or field is left blank."
)


@dataclass(frozen=True)
class _Spec:
    id: str
    label: str
    market: str
    group: str
    report: str
    category: str
    long_col: str
    short_col: str
    spread_col: str
    change_long_col: str
    change_short_col: str


def _spec(row_id: str, label: str, market: str, group: str, report: str) -> _Spec:
    if report == "tff":
        return _Spec(
            row_id, label, market, group, report, "Leveraged funds",
            "Lev_Money_Positions_Long_All",
            "Lev_Money_Positions_Short_All",
            "Lev_Money_Positions_Spread_All",
            "Change_in_Lev_Money_Long_All",
            "Change_in_Lev_Money_Short_All",
        )
    return _Spec(
        row_id, label, market, group, report, "Managed money",
        "M_Money_Positions_Long_All",
        "M_Money_Positions_Short_All",
        "M_Money_Positions_Spread_All",
        "Change_in_M_Money_Long_All",
        "Change_in_M_Money_Short_All",
    )


SPECS: tuple[_Spec, ...] = (
    _spec("usd", "USD", "USD INDEX - ICE FUTURES U.S.", "FX", "tff"),
    _spec("eur", "EUR", "EURO FX - CHICAGO MERCANTILE EXCHANGE", "FX", "tff"),
    _spec("jpy", "JPY", "JAPANESE YEN - CHICAGO MERCANTILE EXCHANGE", "FX", "tff"),
    _spec("gbp", "GBP", "BRITISH POUND - CHICAGO MERCANTILE EXCHANGE", "FX", "tff"),
    _spec("aud", "AUD", "AUSTRALIAN DOLLAR - CHICAGO MERCANTILE EXCHANGE", "FX", "tff"),
    _spec("us2y", "US 2Y", "UST 2Y NOTE - CHICAGO BOARD OF TRADE", "Rates", "tff"),
    _spec("us10y", "US 10Y", "UST 10Y NOTE - CHICAGO BOARD OF TRADE", "Rates", "tff"),
    _spec("wti", "WTI", "WTI-PHYSICAL - NEW YORK MERCANTILE EXCHANGE", "Commodity", "disagg"),
    _spec("gold", "Gold", "GOLD - COMMODITY EXCHANGE INC.", "Commodity", "disagg"),
    _spec("copper", "Copper", "COPPER- #1 - COMMODITY EXCHANGE INC.", "Commodity", "disagg"),
)


def _norm(value: str) -> str:
    return re.sub(r"\s+", " ", value).strip().upper()


def _integer(value: str | None) -> int | None:
    if value is None:
        return None
    text = value.strip().replace(",", "")
    if text in {"", ".", "-"}:
        return None
    try:
        return int(float(text))
    except ValueError:
        return None


def records_from_text(text: str, fieldnames: tuple[str, ...]) -> list[dict[str, str]] | None:
    """Parse a CFTC futures-only file. None means the columns do not line up."""
    rows = [row for row in csv.reader(io.StringIO(text)) if any(cell.strip() for cell in row)]
    if not rows:
        return []
    header = [cell.strip() for cell in rows[0]]
    if header[0] == "Market_and_Exchange_Names":
        names = header
        body = rows[1:]
    else:
        names = list(fieldnames)
        body = rows
    parsed: list[dict[str, str]] = []
    width = len(names)
    for row in body:
        if len(row) != width:
            return None
        parsed.append({name: cell.strip() for name, cell in zip(names, row, strict=True)})
    return parsed


def _blank(spec: _Spec, source: str, note: str) -> CotRow:
    return CotRow(
        id=spec.id,
        label=spec.label,
        market=spec.market,
        group=spec.group,
        category=spec.category,
        source=source,
        status="unavailable",
        note=note,
    )


def rows_for_report(
    text: str | None,
    fieldnames: tuple[str, ...],
    report: str,
    source: str,
) -> list[CotRow]:
    specs = [spec for spec in SPECS if spec.report == report]
    if text is None:
        return [_blank(spec, source, "The CFTC file did not respond.") for spec in specs]
    records = records_from_text(text, fieldnames)
    if records is None:
        return [_blank(spec, source, "The CFTC file column count did not match the 2026 header, so no figures are shown.") for spec in specs]
    by_name = {_norm(row.get("Market_and_Exchange_Names", "")): row for row in records}
    built: list[CotRow] = []
    for spec in specs:
        row = by_name.get(_norm(spec.market))
        if row is None:
            built.append(_blank(spec, source, "This market name is not in the current CFTC file."))
            continue
        long_pos = _integer(row.get(spec.long_col))
        short_pos = _integer(row.get(spec.short_col))
        change_long = _integer(row.get(spec.change_long_col))
        change_short = _integer(row.get(spec.change_short_col))
        net = long_pos - short_pos if long_pos is not None and short_pos is not None else None
        net_change = change_long - change_short if change_long is not None and change_short is not None else None
        built.append(
            CotRow(
                id=spec.id,
                label=spec.label,
                market=spec.market,
                group=spec.group,
                reportDate=row.get("Report_Date_as_YYYY-MM-DD") or None,
                openInterest=_integer(row.get("Open_Interest_All")),
                category=spec.category,
                long=long_pos,
                short=short_pos,
                spread=_integer(row.get(spec.spread_col)),
                net=net,
                netChange=net_change,
                source=source,
                status="ok",
            )
        )
    return built


def board_from_files(tff_text: str | None, disagg_text: str | None) -> CotBoard:
    rows = [
        *rows_for_report(tff_text, TFF_FIELDS, "tff", TFF_SOURCE),
        *rows_for_report(disagg_text, DISAGG_FIELDS, "disagg", DISAGG_SOURCE),
    ]
    dates = sorted({row.reportDate for row in rows if row.reportDate})
    report_date = dates[-1] if len(dates) == 1 else (dates[-1] if dates else None)
    note = NOTE
    if len(dates) > 1:
        note = f"{NOTE} The two files do not share one report date ({', '.join(dates)})."
    return CotBoard(reportDate=report_date, rows=rows, note=note)


def empty_cot(reason: str) -> CotBoard:
    rows = [
        _blank(spec, TFF_SOURCE if spec.report == "tff" else DISAGG_SOURCE, reason)
        for spec in SPECS
    ]
    return CotBoard(rows=rows, note=NOTE)


async def fetch_cot() -> CotBoard:
    timeout = httpx.Timeout(30.0, connect=6.0)
    headers = {"User-Agent": UA}
    async with httpx.AsyncClient(timeout=timeout, follow_redirects=True, headers=headers) as client:
        async def one(url: str) -> str | None:
            try:
                response = await client.get(url)
                response.raise_for_status()
                return response.text
            except Exception as exc:
                log.info("cot %s: %s", url, exc)
                return None

        tff, disagg = await asyncio.gather(one(TFF_URL), one(DISAGG_URL))
    return board_from_files(tff, disagg)
