"""Public option chain from Yahoo. Missing markets stay blank."""

from __future__ import annotations

from app.schemas import OptionChainBoard, OptionContract
from app.symbols import classify, normalize_symbol
from app.util import num

UNAVAILABLE = "Options quotes are unavailable for {symbol}. The public feed did not return an options chain for this symbol or market."


def _quote_price(value: object) -> float | None:
    number = num(value)
    if number is None or number <= 0:
        return None
    return number


def _iv_pct(value: object) -> float | None:
    number = num(value)
    if number is None or number <= 0.001:
        return None
    return number * 100.0 if number <= 3 else number


def _contract(row: dict, side: str) -> OptionContract | None:
    strike = num(row.get("strike"))
    if strike is None:
        return None
    iv = _iv_pct(row.get("impliedVolatility"))
    return OptionContract(
        contract=str(row.get("contractSymbol") or "") or None,
        side=side,  # type: ignore[arg-type]
        strike=strike,
        last=num(row.get("lastPrice")),
        bid=_quote_price(row.get("bid")),
        ask=_quote_price(row.get("ask")),
        volume=num(row.get("volume")),
        openInterest=num(row.get("openInterest")),
        impliedVolatility=iv,
        inTheMoney=bool(row.get("inTheMoney")) if row.get("inTheMoney") is not None else None,
    )


def empty_chain(symbol: str, reason: str) -> OptionChainBoard:
    return OptionChainBoard(
        symbol=symbol,
        available=False,
        expiry=None,
        expiries=[],
        underlying=None,
        calls=[],
        puts=[],
        reason=reason,
        note="Public Yahoo option quotes only. Strikes, prices, and implied volatility are not filled in when the feed has none.",
    )


def chain_from_payload(symbol: str, payload: dict | None, spot: float | None) -> OptionChainBoard:
    if not payload or not payload.get("expiries"):
        return empty_chain(symbol, UNAVAILABLE.format(symbol=symbol))
    calls = [item for item in (_contract(row, "call") for row in payload.get("calls") or []) if item]
    puts = [item for item in (_contract(row, "put") for row in payload.get("puts") or []) if item]
    if not calls and not puts:
        return empty_chain(symbol, UNAVAILABLE.format(symbol=symbol))
    return OptionChainBoard(
        symbol=symbol,
        available=True,
        expiry=str(payload.get("expiry") or "") or None,
        expiries=[str(item) for item in payload.get("expiries") or []],
        underlying=spot if spot is not None else num(payload.get("underlying")),
        calls=calls,
        puts=puts,
        reason=None,
        note="Public Yahoo option quotes. A blank last, bid, ask, or IV means that field was not on the quote.",
    )


def options_supported(symbol: str) -> bool:
    key = normalize_symbol(symbol)
    asset = classify(key)
    return asset in {"equity", "etf"}
