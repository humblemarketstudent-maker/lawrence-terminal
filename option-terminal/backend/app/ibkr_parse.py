"""Parse IBKR market-data fields. Missing values stay missing."""

from __future__ import annotations

from typing import Any

from app.numbers import parse_int, parse_number

TWS_DATA_STATUS = {
    1: "REALTIME",
    2: "FROZEN",
    3: "DELAYED",
    4: "FROZEN_DELAYED",
}
GATEWAY_DATA_STATUS = {
    "R": "REALTIME",
    "D": "DELAYED",
    "Z": "FROZEN",
    "Y": "FROZEN_DELAYED",
}


def status_from_tws(value: Any) -> str | None:
    try:
        code = int(value)
    except (TypeError, ValueError):
        return None
    return TWS_DATA_STATUS.get(code)


def status_from_availability(code: Any) -> str | None:
    text = str(code or "").strip().upper()
    if not text:
        return None
    return GATEWAY_DATA_STATUS.get(text[0])


def parse_last(value: Any) -> tuple[float | None, str | None]:
    """Return (price, prefix). Prefix C means IBKR marked a prior close, not a last trade."""
    if value is None:
        return None, None
    text = str(value).strip()
    if not text:
        return None, None
    prefix = None
    if text[0] in {"C", "H"} and len(text) > 1 and (text[1].isdigit() or text[1] in ".-"):
        prefix = text[0]
        text = text[1:]
    return parse_number(text), prefix


def parse_iv(value: Any) -> float | None:
    """IBKR field 7633 is a percentage. A 0-1 print is treated as a decimal ratio."""
    number = parse_number(value)
    if number is None:
        return None
    if 0 < number <= 1:
        return number * 100.0
    return number


def blank_side() -> dict[str, float | int | None]:
    return {
        "bid": None,
        "ask": None,
        "last": None,
        "volume": None,
        "openInterest": None,
        "impliedVolatility": None,
    }


def side_from_snapshot(row: dict[str, Any] | None) -> dict[str, float | int | None]:
    data = row or {}
    last, prefix = parse_last(_get(data, "31"))
    if prefix == "C":
        last = None
    volume = parse_int(_get(data, "87"))
    return {
        "bid": parse_number(_strip_prefix(_get(data, "84"))),
        "ask": parse_number(_strip_prefix(_get(data, "86"))),
        "last": last,
        "volume": volume,
        "openInterest": parse_int(_get(data, "7638")),
        "impliedVolatility": parse_iv(_get(data, "7633")),
    }


def quote_from_snapshot(row: dict[str, Any] | None) -> dict[str, Any]:
    data = row or {}
    last, prefix = parse_last(_get(data, "31"))
    previous = parse_number(_get(data, "7741"))
    if previous is None and prefix == "C":
        previous = last
        last = None
    change = parse_number(_get(data, "82"))
    change_pct = parse_number(_get(data, "83"))
    if change is None and last is not None and previous not in (None, 0):
        change = last - previous
    if change_pct is None and change is not None and previous not in (None, 0):
        change_pct = change / previous * 100.0
    availability = str(_get(data, "6509") or "").strip() or None
    market_status = status_from_availability(availability) or status_from_tws(_get(data, "marketDataType"))
    return {
        "price": last,
        "bid": parse_number(_strip_prefix(_get(data, "84"))),
        "ask": parse_number(_strip_prefix(_get(data, "86"))),
        "change": change,
        "changePct": change_pct,
        "previousClose": previous,
        "open": parse_number(_get(data, "7295")),
        "high": parse_number(_strip_prefix(_get(data, "70"))),
        "low": parse_number(_strip_prefix(_get(data, "71"))),
        "volume": parse_number(_get(data, "87")),
        "availability": availability,
        "marketDataStatus": market_status,
        "halted": prefix == "H",
    }


def _get(row: dict[str, Any], key: str) -> Any:
    if key in row:
        return row.get(key)
    return row.get(int(key)) if key.isdigit() else None


def _strip_prefix(value: Any) -> Any:
    if value is None:
        return None
    text = str(value).strip()
    if text[:1] in {"C", "H"} and len(text) > 1 and (text[1].isdigit() or text[1] in ".-"):
        return text[1:]
    return value
