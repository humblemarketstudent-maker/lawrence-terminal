"""World cash equity index monitor.

Quotes come from the desk's existing public Yahoo path. Futures are not used.
A row is listed only when that cash symbol returned a usable previous close
on 28 Dec 2026. Symbols that did not quote stay in `omitted`.
"""

from __future__ import annotations

from app.schemas import IndexMonitorBoard, IndexMonitorRow, Quote

# Cash index symbols verified against download_quotes on 2026-12-28.
INDEX_SPECS: tuple[tuple[str, str, str, str], ...] = (
    ("^GSPC", "S&P 500", "Americas", "USD"),
    ("^IXIC", "Nasdaq Composite", "Americas", "USD"),
    ("^DJI", "Dow Jones Industrial", "Americas", "USD"),
    ("^NDX", "Nasdaq 100", "Americas", "USD"),
    ("^RUT", "Russell 2000", "Americas", "USD"),
    ("^GSPTSE", "S&P/TSX Composite", "Americas", "CAD"),
    ("^BVSP", "Bovespa", "Americas", "BRL"),
    ("^MXX", "S&P/BMV IPC", "Americas", "MXN"),
    ("^FTSE", "FTSE 100", "Europe", "GBP"),
    ("^GDAXI", "DAX", "Europe", "EUR"),
    ("^STOXX50E", "Euro Stoxx 50", "Europe", "EUR"),
    ("^FCHI", "CAC 40", "Europe", "EUR"),
    ("^AEX", "AEX", "Europe", "EUR"),
    ("^SSMI", "SMI", "Europe", "CHF"),
    ("^IBEX", "IBEX 35", "Europe", "EUR"),
    ("^HSI", "Hang Seng", "Asia", "HKD"),
    ("^HSCE", "Hang Seng China Enterprises", "Asia", "HKD"),
    ("HSTECH.HK", "Hang Seng TECH", "Asia", "HKD"),
    ("^N225", "Nikkei 225", "Asia", "JPY"),
    ("^KS11", "KOSPI", "Asia", "KRW"),
    ("^TWII", "TWSE", "Asia", "TWD"),
    ("000001.SS", "Shanghai Composite", "Asia", "CNY"),
    ("399001.SZ", "Shenzhen Component", "Asia", "CNY"),
    ("000300.SS", "CSI 300", "Asia", "CNY"),
    ("399006.SZ", "ChiNext", "Asia", "CNY"),
    ("^STI", "Straits Times", "Asia", "SGD"),
    ("^NSEI", "Nifty 50", "Asia", "INR"),
    ("^BSESN", "BSE Sensex", "Asia", "INR"),
    ("^JKSE", "Jakarta Composite", "Asia", "IDR"),
    ("^KLSE", "FTSE Bursa Malaysia KLCI", "Asia", "MYR"),
    ("PSEI.PS", "PSEi", "Asia", "PHP"),
    ("^SET.BK", "SET", "Asia", "THB"),
    ("^AXJO", "S&P/ASX 200", "Asia", "AUD"),
    ("^NZ50", "S&P/NZX 50", "Asia", "NZD"),
)

OMITTED: tuple[tuple[str, str], ...] = (
    ("^HSTECH", "No public cash quote. Hang Seng TECH is listed as HSTECH.HK, which did quote."),
    ("^PSI", "No public cash quote. PSEi is listed as PSEI.PS, which did quote."),
    ("^FTMIB", "FTSE MIB cash symbol returned no quote."),
    ("^MERV", "S&P Merval returned a level but no usable daily change."),
)

NOTE = (
    "Cash equity indices only. Levels and changes are the public Yahoo quote versus the previous close. "
    "Futures are not substituted. Asia is listed in full from the cash symbols that quoted."
)


def index_symbols() -> list[str]:
    return [symbol for symbol, _name, _region, _currency in INDEX_SPECS]


def _usable(quote: Quote | None) -> bool:
    return bool(
        quote
        and not quote.sample
        and quote.status == "ok"
        and quote.price is not None
        and quote.previousClose is not None
        and quote.change is not None
    )


def build_index_monitor(quotes: dict[str, Quote], *, attempted: set[str], live: bool) -> IndexMonitorBoard:
    rows: list[IndexMonitorRow] = []
    for symbol, name, region, currency in INDEX_SPECS:
        quote = quotes.get(symbol)
        if _usable(quote):
            assert quote is not None
            rows.append(
                IndexMonitorRow(
                    symbol=symbol,
                    name=name,
                    region=region,
                    currency=quote.currency or currency,
                    price=quote.price,
                    change=quote.change,
                    changePct=quote.changePct,
                    previousClose=quote.previousClose,
                    status="ok",
                    reason=None,
                )
            )
            continue
        if not live:
            status, reason = "unavailable", "Live feed off"
        elif symbol not in attempted:
            status, reason = "pending", None
        else:
            status, reason = "unavailable", "No live cash quote"
        rows.append(
            IndexMonitorRow(
                symbol=symbol,
                name=name,
                region=region,
                currency=currency,
                status=status,  # type: ignore[arg-type]
                reason=reason,
            )
        )
    omitted = [{"symbol": symbol, "reason": reason} for symbol, reason in OMITTED]
    return IndexMonitorBoard(rows=rows, omitted=omitted, note=NOTE)


def empty_index_monitor(reason: str) -> IndexMonitorBoard:
    rows = [
        IndexMonitorRow(symbol=symbol, name=name, region=region, currency=currency, status="unavailable", reason=reason)
        for symbol, name, region, currency in INDEX_SPECS
    ]
    omitted = [{"symbol": symbol, "reason": note} for symbol, note in OMITTED]
    return IndexMonitorBoard(rows=rows, omitted=omitted, note=reason)
