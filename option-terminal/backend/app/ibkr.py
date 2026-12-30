"""Read-only IBKR quotes from Client Portal Gateway or TWS.

Option prices, implied volatility, and open interest come only from the
connected IBKR session. A missing field stays blank. This module never
places orders and never substitutes a delayed HKEX option print.
"""

from __future__ import annotations

import calendar
import logging
import math
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone
from typing import Any, Callable

import httpx

from app import ibkr_config
from app.cache import TtlCache
from app.ibkr_parse import (
    blank_side,
    quote_from_snapshot,
    side_from_snapshot,
    status_from_availability,
    status_from_tws,
)
from app.numbers import parse_number
from app.symbols import BOOK, Underlying

log = logging.getLogger("option-terminal.ibkr")

_cache = TtlCache()
_lock = threading.Lock()
_tws_lock = threading.Lock()
_tws_ib: Any = None
_status_cache: dict[str, Any] = {"at": 0.0, "payload": None}
_runtime_scheme: str | None = None
_market_data_status: str | None = None
_tws_skip_until = 0.0
_tws_unanswered_until = 0.0
_tws_job_started = 0.0
_tws_pool = ThreadPoolExecutor(max_workers=1, thread_name_prefix="option-tws")

# ib_async waits forever when RequestTimeout is 0. A paper TWS session can
# accept the socket and then never finish the next request, which left
# /api/board loading and the eight panels blank.
TWS_CONNECT_TIMEOUT = 4.0
TWS_REQUEST_TIMEOUT = 8.0
TWS_CALL_TIMEOUT = 12.0
TWS_CHAIN_TIMEOUT = 45.0
TWS_SKIP_SECONDS = 8.0
TWS_HANG_SECONDS = 45.0
TWS_STREAM_WAIT = 6.0
TWS_OPTION_STREAM_WAIT = 4.0
TWS_OPTION_STREAM_MIN = 1.2
TWS_OPTION_STREAM_STALL = 0.8
TWS_OPTION_QUOTE_STRIKES = 16
STRIKE_WINDOW = 0.10
EXPIRY_MONTHS = 3
HKT = timezone(timedelta(hours=8))

SNAPSHOT_FIELDS = "31,70,71,82,83,84,86,87,6509,7295,7633,7638,7741"
UNDERLYING_FIELDS = "31,70,71,82,83,84,86,87,6509,7295,7741"

DISCONNECTED_NOTE = (
    "Trader Workstation is not connected. Option quotes, implied volatility, and open interest are blank. "
    "Delayed HKEX option quotes are not used."
)


def status(force: bool = False) -> dict[str, Any]:
    now = time.time()
    cached = _status_cache.get("payload")
    if not force and cached is not None and now - float(_status_cache.get("at") or 0) < 4:
        return cached
    cfg = ibkr_config.current()
    if cfg.transport == "tws":
        payload = _tws_status(cfg)
    else:
        payload = _gateway_status(cfg)
    payload["marketDataStatus"] = _market_data_status if payload.get("connected") else None
    _status_cache["at"] = now
    _status_cache["payload"] = payload
    return payload


def reset_status() -> None:
    global _runtime_scheme, _market_data_status, _tws_skip_until, _tws_unanswered_until, _tws_job_started
    _status_cache["at"] = 0.0
    _status_cache["payload"] = None
    _runtime_scheme = None
    _market_data_status = None
    _tws_skip_until = 0.0
    _tws_unanswered_until = 0.0
    _tws_job_started = 0.0
    _cache.clear()
    _drop_tws()


def _on_tws_thread() -> bool:
    return threading.current_thread().name.startswith("option-tws")


def _run_tws_job(fn: Callable[[], Any]) -> Any:
    global _tws_job_started
    _tws_job_started = time.time()
    try:
        return fn()
    finally:
        _tws_job_started = 0.0


def _tws_job_running() -> bool:
    return _tws_job_started > 0.0


def _run_tws(fn: Callable[[], Any], timeout: float = TWS_CALL_TIMEOUT, soft: bool = False) -> Any:
    """Run every TWS call on one thread so the ib_async event loop stays usable."""
    if _on_tws_thread():
        return fn()
    future = _tws_pool.submit(_run_tws_job, fn)
    try:
        return future.result(timeout=timeout)
    except TimeoutError as exc:
        # In Python 3, concurrent.futures.TimeoutError is TimeoutError.
        # A finished future means IBKR itself timed out one request.
        # That must not drop a TWS session that is still connected.
        if future.done():
            # A slow option-chain lookup must not skip expiries on the other panels.
            if not soft:
                _note_tws_unanswered()
            raise
        # The worker is still busy. A status check or a second board load can
        # hit this while delayed quotes are still arriving. Warning 10167 means
        # IBKR is displaying delayed data, not that the session died.
        started = _tws_job_started
        if started and time.time() - started < TWS_HANG_SECONDS:
            raise TimeoutError("Trader Workstation did not answer in time.") from exc
        _note_tws_timeout()
        raise TimeoutError("Trader Workstation did not answer in time.") from exc


def _note_tws_timeout() -> None:
    global _tws_skip_until, _market_data_status
    _tws_skip_until = time.time() + TWS_SKIP_SECONDS
    _market_data_status = None
    _status_cache["at"] = 0.0
    _status_cache["payload"] = None
    _cache.clear()
    _tws_pool.submit(_drop_tws_locked)


def _tws_skipped() -> bool:
    return time.time() < _tws_skip_until


def _note_tws_unanswered() -> None:
    global _tws_unanswered_until
    _tws_unanswered_until = time.time() + TWS_SKIP_SECONDS


def _tws_unanswered() -> bool:
    return time.time() < _tws_unanswered_until


def _guard_tws_request() -> None:
    if _tws_unanswered():
        raise TimeoutError("Trader Workstation did not answer the last request.")


def _remember_status(status_name: str | None) -> None:
    global _market_data_status
    if status_name:
        _market_data_status = status_name


def disconnected_quote(item: Underlying, reason: str) -> dict[str, Any]:
    return {
        "id": item.id,
        "display": item.display,
        "name": item.name,
        "kind": item.kind,
        "status": "unavailable",
        "price": None,
        "bid": None,
        "ask": None,
        "change": None,
        "changePct": None,
        "previousClose": None,
        "open": None,
        "high": None,
        "low": None,
        "volume": None,
        "currency": "HKD",
        "asOf": None,
        "source": None,
        "availability": None,
        "marketDataStatus": None,
        "conid": item.conid,
        "conidVerified": False,
        "note": reason,
    }


def quote_for(item: Underlying, fresh: bool = False) -> dict[str, Any]:
    link = status()
    if not link.get("connected"):
        return disconnected_quote(item, link.get("detail") or DISCONNECTED_NOTE)
    verified = _verify_conid(item)
    if not verified.get("ok"):
        return disconnected_quote(item, verified.get("detail") or "IBKR contract id did not match.")
    try:
        if fresh:
            _cache.drop(f"snap:{item.conid}")
        raw = _snapshot([item.conid], UNDERLYING_FIELDS).get(item.conid)
    except Exception as exc:  # noqa: BLE001
        log.info("IBKR quote %s failed: %s", item.id, exc)
        return disconnected_quote(item, f"IBKR did not return a quote for {item.display}.")
    parsed = quote_from_snapshot(raw)
    if parsed.get("price") is None and parsed.get("bid") is None and parsed.get("ask") is None:
        payload = disconnected_quote(
            item,
            "IBKR is connected, but this contract has no last, bid, or ask on the current session.",
        )
        payload["conidVerified"] = True
        payload["availability"] = parsed.get("availability")
        payload["marketDataStatus"] = parsed.get("marketDataStatus")
        _remember_status(parsed.get("marketDataStatus"))
        payload["previousClose"] = parsed.get("previousClose")
        payload["open"] = parsed.get("open")
        payload["high"] = parsed.get("high")
        payload["low"] = parsed.get("low")
        payload["volume"] = parsed.get("volume")
        return payload
    payload = {
        "id": item.id,
        "display": item.display,
        "name": item.name,
        "kind": item.kind,
        "status": "ok",
        "price": parsed.get("price"),
        "bid": parsed.get("bid"),
        "ask": parsed.get("ask"),
        "change": parsed.get("change"),
        "changePct": parsed.get("changePct"),
        "previousClose": parsed.get("previousClose"),
        "open": parsed.get("open"),
        "high": parsed.get("high"),
        "low": parsed.get("low"),
        "volume": parsed.get("volume"),
        "currency": "HKD",
        "asOf": datetime.utcnow().isoformat() + "Z",
        "source": "IBKR",
        "availability": parsed.get("availability"),
        "marketDataStatus": parsed.get("marketDataStatus"),
        "conid": item.conid,
        "conidVerified": True,
        "note": _availability_note(parsed.get("availability"), parsed.get("marketDataStatus")),
    }
    _remember_status(parsed.get("marketDataStatus"))
    return payload


def expiries_for(item: Underlying) -> list[dict[str, Any]]:
    link = status()
    if not link.get("connected"):
        return []
    today = _today_hkt()
    cutoff = _expiry_cutoff(today)
    key = f"exp:{item.id}:{link.get('transport')}:{link.get('host')}:{link.get('port')}:{today.isoformat()}:{cutoff.isoformat()}"
    cached = _cache.get(key)
    if cached is not None:
        return [row for row in cached if _expiry_within_limit(str(row.get("maturity") or ""), cutoff, today)]
    cfg = ibkr_config.current()
    try:
        rows = _tws_expiries(item) if cfg.transport == "tws" else _gateway_expiries(item)
    except Exception as exc:  # noqa: BLE001
        log.info("IBKR expiries %s failed: %s", item.id, exc)
        rows = []
    rows = [row for row in rows if _expiry_within_limit(str(row.get("maturity") or ""), cutoff, today)]
    rows.sort(key=lambda row: (row.get("sortDate") or "9999", 0 if row.get("kind") == "monthly" else 1, row["id"]))
    for row in rows:
        row.pop("sortDate", None)
    # An empty list after a timeout must not stick for five minutes.
    if rows:
        return _cache.set(key, rows, 300)
    return rows


def chain_for(item: Underlying, expiry_id: str) -> dict[str, Any]:
    payload = {"rows": [], "asOf": None, "source": None}
    for payload in chain_updates(item, expiry_id):
        pass
    return payload


def chain_updates(item: Underlying, expiry_id: str):
    link = status()
    if not link.get("connected"):
        yield {"rows": [], "asOf": None, "source": None, "complete": True}
        return
    # The underlying snapshot is short-lived. A slow expiry lookup must not
    # drop the +/- 10% window, and a moved spot must be read again from IBKR.
    if _cache.get(f"snap:{item.conid}") is None:
        try:
            _snapshot([item.conid], UNDERLYING_FIELDS)
        except Exception as exc:  # noqa: BLE001
            log.info("IBKR underlying spot %s failed: %s", item.id, exc)
    spot = _underlying_spot(item.conid)
    key = f"chain:{item.id}:{expiry_id}:{spot if spot is not None else 'none'}"
    cached = _cache.get(key)
    if cached is not None and cached.get("spot") == spot:
        yield {**cached, "complete": True}
        return
    cfg = ibkr_config.current()
    try:
        if cfg.transport == "tws":
            payload = {"rows": [], "asOf": None, "source": "IBKR"}
            for payload in _tws_chain_updates(item, expiry_id):
                yield payload
        else:
            payload = _gateway_chain(item, expiry_id)
            payload["complete"] = True
            yield payload
    except Exception as exc:  # noqa: BLE001
        log.info("IBKR chain %s %s failed: %s", item.id, expiry_id, exc)
        payload = {"rows": [], "asOf": None, "source": "IBKR", "complete": True}
        yield payload
        return
    if payload.get("rows") and payload.get("complete"):
        _cache.set(key, {k: v for k, v in payload.items() if k != "complete"}, 8)


def _availability_note(code: str | None, market_status: str | None = None) -> str:
    status_name = market_status or status_from_availability(code)
    if status_name == "REALTIME":
        return "IBKR REALTIME quote. This quote is live."
    if status_name == "DELAYED":
        return "IBKR DELAYED quote. This is not a live quote. HKEX delayed option quotes are not used."
    if status_name == "FROZEN":
        return "IBKR FROZEN quote."
    if status_name == "FROZEN_DELAYED":
        return "IBKR FROZEN_DELAYED quote. This is not a live quote."
    if code and str(code)[0].upper() == "N":
        return "IBKR reports no market-data subscription for this contract."
    return "Quote from the connected IBKR session."


def _verify_conid(item: Underlying) -> dict[str, Any]:
    key = f"verify:{item.conid}"
    cached = _cache.get(key)
    if cached is not None:
        return cached
    cfg = ibkr_config.current()
    try:
        info = _tws_contract(item) if cfg.transport == "tws" else _gateway_contract(item.conid)
    except Exception as exc:  # noqa: BLE001
        log.info("IBKR contract %s failed: %s", item.conid, exc)
        return {"ok": False, "detail": f"IBKR did not confirm contract {item.conid} for {item.display}."}
    conid = int(info.get("conid") or 0)
    symbol = str(info.get("symbol") or "").upper()
    exchange = str(info.get("exchange") or info.get("listingExchange") or "").upper()
    expected_symbols = {item.ib_symbol.upper(), item.display.upper(), item.id.upper()}
    if item.hkex_code:
        expected_symbols.add(item.hkex_code.upper())
        expected_symbols.add(item.hkex_code.zfill(4))
    symbol_ok = _symbol_matches(item, symbol, expected_symbols)
    exchange_ok = (not exchange) or item.ib_exchange in exchange or exchange in {item.ib_exchange, "SEHK", "HKFE"}
    if conid and conid != item.conid:
        result = {
            "ok": False,
            "detail": (
                f"IBKR returned conid {conid} for {item.display}; "
                f"Option Terminal expects {item.conid} on {item.ib_exchange}."
            ),
        }
    elif not symbol_ok or not exchange_ok:
        result = {
            "ok": False,
            "detail": (
                f"IBKR contract {item.conid} resolved to {symbol or 'unknown'} "
                f"{exchange or ''}, which does not match {item.ib_symbol} {item.ib_exchange}."
            ),
        }
    else:
        result = {"ok": True, "detail": None, "info": info}
    if result.get("ok") and isinstance(info, dict):
        symbol_text = str(info.get("symbol") or "").strip()
        if symbol_text:
            _cache.set(f"ibsym:{item.conid}", symbol_text, 600)
    return _cache.set(key, result, 600)


def _symbol_matches(item: Underlying, symbol: str, expected_symbols: set[str] | None = None) -> bool:
    if not symbol:
        return True
    expected = set(expected_symbols or ())
    expected.update({item.ib_symbol.upper(), item.ib_opt_symbol.upper(), item.display.upper(), item.id.upper(), item.ats.upper()})
    if item.hkex_code:
        expected.add(item.hkex_code.upper())
        expected.add(item.hkex_code.zfill(4))
    if item.id == "HSCEI":
        expected.update({"HHI", "HHI.HK", "HSCEI"})
    if symbol in expected or symbol.lstrip("0") == item.ib_symbol.lstrip("0"):
        return True
    # IBKR names the HSCEI index contract HHI.HK. The stem is still HHI.
    if symbol.endswith(".HK") and symbol[:-3] in expected:
        return True
    return False


def _lookup_symbols(item: Underlying, qualified: str = "", trading_class: str = "") -> list[str]:
    symbols: list[str] = []
    candidates = [qualified]
    if item.id == "HSCEI":
        candidates.append("HHI.HK")
    candidates.extend([item.ib_opt_symbol, item.ib_symbol, item.monthly_class, trading_class])
    for symbol in candidates:
        text = str(symbol or "").strip()
        if text and text not in symbols:
            symbols.append(text)
    return symbols


def _qualified_symbol(item: Underlying) -> str:
    cached = _cache.get(f"ibsym:{item.conid}")
    if isinstance(cached, str) and cached.strip():
        return cached.strip()
    return ""


def _active_gateway_cfg() -> ibkr_config.IbkrConfig:
    cfg = ibkr_config.current()
    if _runtime_scheme and cfg.transport == "cpgateway" and _runtime_scheme != cfg.scheme:
        return ibkr_config.IbkrConfig(
            transport=cfg.transport,
            host=cfg.host,
            port=cfg.port,
            client_id=cfg.client_id,
            scheme=_runtime_scheme,
        )
    return cfg


def _gateway_base(cfg: ibkr_config.IbkrConfig) -> str:
    return f"{cfg.scheme}://{cfg.host}:{cfg.port}/v1/api"


def _gateway_client(cfg: ibkr_config.IbkrConfig) -> httpx.Client:
    return httpx.Client(timeout=httpx.Timeout(8.0, connect=1.5), verify=False, follow_redirects=True)


def _gateway_get(cfg: ibkr_config.IbkrConfig, path: str, params: dict[str, Any] | None = None) -> Any:
    url = f"{_gateway_base(cfg)}{path}"
    with _gateway_client(cfg) as client:
        response = client.get(url, params=params)
        response.raise_for_status()
        if not response.content:
            return None
        return response.json()


def _gateway_status(cfg: ibkr_config.IbkrConfig) -> dict[str, Any]:
    global _runtime_scheme
    base = {
        "connected": False,
        "authenticated": False,
        "transport": "cpgateway",
        "host": cfg.host,
        "port": cfg.port,
        "scheme": cfg.scheme,
        "label": cfg.label(),
        "clientId": cfg.client_id,
        "detail": (
            f"IBKR disconnected. Client Portal Gateway at {cfg.host}:{cfg.port} is not reachable. "
            "Option quotes are blank."
        ),
    }
    try:
        payload = _gateway_get(cfg, "/iserver/auth/status")
    except Exception as exc:  # noqa: BLE001
        log.info("Client Portal Gateway status failed: %s", exc)
        # Some local setups answer on HTTP. Try once if HTTPS failed and scheme was the default.
        if cfg.scheme == "https":
            try:
                alt = ibkr_config.IbkrConfig(
                    transport=cfg.transport,
                    host=cfg.host,
                    port=cfg.port,
                    client_id=cfg.client_id,
                    scheme="http",
                )
                payload = _gateway_get(alt, "/iserver/auth/status")
                _runtime_scheme = "http"
                cfg = alt
                base["scheme"] = "http"
            except Exception as http_exc:  # noqa: BLE001
                log.info("Client Portal Gateway HTTP status failed: %s", http_exc)
                return base
        else:
            return base
    if not isinstance(payload, dict):
        base["detail"] = "Client Portal Gateway answered without an authentication status."
        return base
    _runtime_scheme = cfg.scheme
    authenticated = bool(payload.get("authenticated"))
    connected_flag = bool(payload.get("connected"))
    if authenticated and connected_flag:
        try:
            _gateway_get(cfg, "/iserver/accounts")
        except Exception as exc:  # noqa: BLE001
            log.info("IBKR accounts preflight failed: %s", exc)
        base.update(
            {
                "connected": True,
                "authenticated": True,
                "detail": f"IBKR connected through {cfg.label()}.",
            }
        )
        return base
    if connected_flag and not authenticated:
        base["detail"] = (
            f"Client Portal Gateway at {cfg.host}:{cfg.port} is running, but the IBKR session is not logged in. "
            "Option quotes are blank."
        )
        return base
    base["detail"] = (
        f"Client Portal Gateway at {cfg.host}:{cfg.port} is not authenticated. Option quotes are blank."
    )
    return base


def _gateway_contract(conid: int) -> dict[str, Any]:
    cfg = _active_gateway_cfg()
    payload = _gateway_get(cfg, f"/iserver/contract/{conid}/info")
    if not isinstance(payload, dict):
        raise RuntimeError("contract info missing")
    return {
        "conid": int(payload.get("con_id") or payload.get("conid") or conid),
        "symbol": payload.get("symbol") or payload.get("local_symbol"),
        "exchange": payload.get("exchange") or payload.get("listingExchange"),
        "listingExchange": payload.get("listingExchange"),
        "secType": payload.get("instrument_type") or payload.get("secType"),
        "name": payload.get("company_name") or payload.get("companyName"),
    }


def _gateway_search(item: Underlying) -> dict[str, Any] | None:
    cfg = _active_gateway_cfg()
    # Derivative discovery requires a search before strikes or contract info.
    for symbol in _lookup_symbols(item, _qualified_symbol(item)):
        payload = _gateway_get(
            cfg,
            "/iserver/secdef/search",
            {"symbol": symbol, "secType": item.ib_sec_type},
        )
        rows = payload if isinstance(payload, list) else []
        for row in rows:
            if not isinstance(row, dict):
                continue
            try:
                conid = int(row.get("conid"))
            except (TypeError, ValueError):
                continue
            if conid == item.conid:
                found_symbol = str(row.get("symbol") or symbol).strip()
                if found_symbol:
                    _cache.set(f"ibsym:{item.conid}", found_symbol, 600)
                return row
    return None


def _opt_months(search_row: dict[str, Any]) -> tuple[str, list[str]]:
    sections = search_row.get("sections") or []
    chosen_type = "OPT"
    months: list[str] = []
    for section in sections:
        if not isinstance(section, dict):
            continue
        sec_type = str(section.get("secType") or "")
        if sec_type not in {"OPT", "FOP"}:
            continue
        raw = str(section.get("months") or "")
        found = [part.strip() for part in raw.split(";") if part.strip()]
        if found:
            chosen_type = sec_type
            months = found
            if sec_type == "OPT":
                break
    return chosen_type, months


def _gateway_expiries(item: Underlying) -> list[dict[str, Any]]:
    search_row = _gateway_search(item)
    if not search_row:
        return []
    sec_type, months = _opt_months(search_row)
    if not months:
        return []
    found: dict[str, dict[str, Any]] = {}
    # One mid-chain probe per month is enough to learn maturity dates and weekly classes.
    # Months after the three-month window are not requested.
    today = _today_hkt()
    cutoff = _expiry_cutoff(today)
    for month in months[:16]:
        if not _month_token_within_limit(month, cutoff, today):
            continue
        strikes = _gateway_strikes(item.conid, sec_type, month, item.ib_exchange)
        sample = _sample_strike(strikes)
        if sample is None:
            continue
        for contract in _gateway_contracts(item.conid, sec_type, month, sample, item.ib_exchange):
            expiry = _expiry_from_contract(item, contract)
            if expiry:
                found[expiry["id"]] = expiry
    return list(found.values())


def _gateway_strikes(conid: int, sec_type: str, month: str, exchange: str) -> list[float]:
    cfg = _active_gateway_cfg()
    payload = _gateway_get(
        cfg,
        "/iserver/secdef/strikes",
        {"conid": str(conid), "sectype": sec_type, "month": month, "exchange": exchange},
    )
    if not isinstance(payload, dict):
        return []
    values = []
    for side in ("call", "put"):
        for item in payload.get(side) or []:
            number = parse_number(item)
            if number is not None:
                values.append(number)
    return sorted(set(values))


def _sample_strike(strikes: list[float]) -> float | None:
    if not strikes:
        return None
    return strikes[len(strikes) // 2]


def _gateway_contracts(
    conid: int,
    sec_type: str,
    month: str,
    strike: float,
    exchange: str,
) -> list[dict[str, Any]]:
    cfg = _active_gateway_cfg()
    payload = _gateway_get(
        cfg,
        "/iserver/secdef/info",
        {
            "conid": str(conid),
            "secType": sec_type,
            "month": month,
            "strike": str(strike),
            "exchange": exchange,
        },
    )
    if isinstance(payload, list):
        return [row for row in payload if isinstance(row, dict)]
    if isinstance(payload, dict):
        return [payload]
    return []


def _expiry_from_contract(item: Underlying, contract: dict[str, Any]) -> dict[str, Any] | None:
    maturity = str(contract.get("maturityDate") or "").strip()
    trading_class = str(contract.get("tradingClass") or "").strip().upper()
    if not maturity:
        return None
    weekly = trading_class.endswith("W") or trading_class == item.weekly_class
    label = _label_maturity(maturity)
    return {
        "id": f"{maturity}:{trading_class or ('W' if weekly else 'M')}",
        "label": f"{label} · {'Weekly' if weekly else 'Monthly'}",
        "kind": "weekly" if weekly else "monthly",
        "maturity": maturity,
        "tradingClass": trading_class,
        "month": _month_token(maturity),
        "sortDate": _sort_date(maturity),
    }


def _label_maturity(maturity: str) -> str:
    if len(maturity) == 8 and maturity.isdigit():
        try:
            return datetime.strptime(maturity, "%Y%m%d").strftime("%d-%b-%y")
        except ValueError:
            return maturity
    return maturity


def _today_hkt() -> date:
    return datetime.now(HKT).date()


def _add_months(day: date, months: int) -> date:
    month_index = day.month - 1 + months
    year = day.year + month_index // 12
    month = month_index % 12 + 1
    last = calendar.monthrange(year, month)[1]
    return date(year, month, min(day.day, last))


def _expiry_cutoff(today: date | None = None) -> date:
    return _add_months(today or _today_hkt(), EXPIRY_MONTHS)


def _expiry_within_limit(maturity: str, cutoff: date | None = None, today: date | None = None) -> bool:
    today = today or _today_hkt()
    cutoff = cutoff or _expiry_cutoff(today)
    text = str(maturity or "").strip()
    if len(text) >= 8 and text[:8].isdigit():
        try:
            expiry = datetime.strptime(text[:8], "%Y%m%d").date()
        except ValueError:
            return False
        return today <= expiry <= cutoff
    if len(text) >= 6 and text[:6].isdigit():
        # A month-only IBKR expiry stays only when that month still overlaps the rolling window.
        year = int(text[:4])
        month = int(text[4:6])
        if month < 1 or month > 12:
            return False
        first = date(year, month, 1)
        last = date(year, month, calendar.monthrange(year, month)[1])
        return last >= today and first <= cutoff
    return False


def _month_token_within_limit(month: str, cutoff: date, today: date | None = None) -> bool:
    today = today or _today_hkt()
    text = str(month or "").strip().upper()
    for fmt in ("%b%y", "%b%Y", "%Y%m"):
        try:
            parsed = datetime.strptime(text, fmt)
        except ValueError:
            continue
        first = date(parsed.year, parsed.month, 1)
        last = date(parsed.year, parsed.month, calendar.monthrange(parsed.year, parsed.month)[1])
        return last >= today and first <= cutoff
    return True


def _sort_date(maturity: str) -> str:
    if len(maturity) == 8 and maturity.isdigit():
        return f"{maturity[:4]}-{maturity[4:6]}-{maturity[6:]}"
    return maturity


def _month_token(maturity: str) -> str:
    if len(maturity) >= 6 and maturity[:6].isdigit():
        try:
            return datetime.strptime(maturity[:6], "%Y%m").strftime("%b%y").upper()
        except ValueError:
            return maturity
    return maturity


def _gateway_chain(item: Underlying, expiry_id: str) -> dict[str, Any]:
    expiries = expiries_for(item)
    chosen = next((row for row in expiries if row["id"] == expiry_id), None)
    if chosen is None:
        return {"rows": [], "asOf": None, "source": "IBKR"}
    search_row = _gateway_search(item)
    if not search_row:
        return {"rows": [], "asOf": None, "source": "IBKR"}
    sec_type, _months = _opt_months(search_row)
    month = chosen.get("month") or _month_token(str(chosen.get("maturity") or ""))
    strikes = _gateway_strikes(item.conid, sec_type, month, item.ib_exchange)
    strikes = _shown_strikes(strikes, _underlying_spot(item.conid))
    contracts: dict[tuple[float, str], int] = {}

    def resolve_strike(strike: float) -> None:
        for contract in _gateway_contracts(item.conid, sec_type, month, strike, item.ib_exchange):
            maturity = str(contract.get("maturityDate") or "")
            trading_class = str(contract.get("tradingClass") or "").upper()
            if maturity != chosen.get("maturity"):
                continue
            if chosen.get("tradingClass") and trading_class and trading_class != chosen.get("tradingClass"):
                continue
            right = str(contract.get("right") or "").upper()[:1]
            try:
                opt_conid = int(contract.get("conid"))
            except (TypeError, ValueError):
                continue
            if right in {"C", "P"}:
                contracts[(strike, right)] = opt_conid

    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(resolve_strike, strikes))

    conids = sorted(set(contracts.values()))
    snaps = _snapshot(conids, SNAPSHOT_FIELDS) if conids else {}
    rows = []
    for strike in strikes:
        call_id = contracts.get((strike, "C"))
        put_id = contracts.get((strike, "P"))
        if call_id is None and put_id is None:
            continue
        rows.append(
            {
                "strike": strike,
                "call": side_from_snapshot(snaps.get(call_id)) if call_id else blank_side(),
                "put": side_from_snapshot(snaps.get(put_id)) if put_id else blank_side(),
            }
        )
    return {
        "rows": rows,
        "asOf": datetime.utcnow().isoformat() + "Z",
        "source": "IBKR",
    }


def _snapshot(conids: list[int], fields: str) -> dict[int, dict[str, Any]]:
    if not conids:
        return {}
    cfg = _active_gateway_cfg()
    if ibkr_config.current().transport == "tws":
        return _tws_snapshot(conids)
    out: dict[int, dict[str, Any]] = {}
    for start in range(0, len(conids), 40):
        batch = conids[start : start + 40]
        joined = ",".join(str(conid) for conid in batch)
        # First request opens the stream. Later requests carry the fields.
        _gateway_get(cfg, "/iserver/marketdata/snapshot", {"conids": joined, "fields": fields})
        payload: Any = None
        for _attempt in range(4):
            time.sleep(0.35)
            payload = _gateway_get(cfg, "/iserver/marketdata/snapshot", {"conids": joined, "fields": fields})
            if _snapshot_ready(payload):
                break
        if not isinstance(payload, list):
            continue
        for row in payload:
            if not isinstance(row, dict):
                continue
            try:
                conid = int(row.get("conid") or row.get("conidEx") or 0)
            except (TypeError, ValueError):
                continue
            if conid:
                out[conid] = row
    return out


def _snapshot_ready(payload: Any) -> bool:
    if not isinstance(payload, list) or not payload:
        return False
    for row in payload:
        if not isinstance(row, dict):
            return False
        if any(key in row for key in ("31", "84", "86", "7633", "6509")):
            return True
    return False


def _ensure_tws() -> Any:
    return _run_tws(_ensure_tws_locked, timeout=TWS_CONNECT_TIMEOUT + TWS_REQUEST_TIMEOUT)


def _ensure_tws_locked() -> Any:
    global _tws_ib
    from ib_async import IB, StartupFetchNONE

    if _tws_skipped():
        raise TimeoutError("Trader Workstation did not answer in time.")
    cfg = ibkr_config.current()
    with _tws_lock:
        if _tws_ib is not None and _tws_ib.isConnected():
            return _tws_ib
        ib = IB()
        # Default RequestTimeout is 0, which waits forever after TWS accepts.
        ib.RequestTimeout = TWS_REQUEST_TIMEOUT
        ib.connect(
            cfg.host,
            cfg.port,
            clientId=cfg.client_id,
            timeout=TWS_CONNECT_TIMEOUT,
            readonly=True,
            fetchFields=StartupFetchNONE,
        )
        # Ask for live first. If IBKR only has delayed data, the quote path
        # requests delayed ticks and keeps those prices labeled DELAYED.
        ib.reqMarketDataType(1)
        _tws_ib = ib
        return ib


def _tws_request_type(ib: Any, data_type: int) -> None:
    ib.reqMarketDataType(data_type)


def _ticker_has_price(ticker: Any) -> bool:
    return any(_clean_float(getattr(ticker, field, None)) is not None for field in ("last", "bid", "ask"))


def _ticker_is_realtime(ticker: Any) -> bool:
    return status_from_tws(getattr(ticker, "marketDataType", None)) == "REALTIME" and _ticker_has_price(ticker)


def _prefer_live_or_delayed(ib: Any, load_tickers):
    """Keep IBKR delayed quotes. Use live only when IBKR marks the ticks REALTIME."""
    if _market_data_status in {"DELAYED", "FROZEN_DELAYED"}:
        _tws_request_type(ib, 3)
        return load_tickers()
    _tws_request_type(ib, 1)
    tickers = load_tickers()
    if tickers and any(_ticker_is_realtime(ticker) for ticker in tickers):
        return tickers
    if tickers and any(_ticker_has_price(ticker) for ticker in tickers):
        # IBKR already returned delayed, frozen, or frozen-delayed prices.
        return tickers
    _cancel_tickers(ib, tickers)
    # Delayed quotes are a stream. Snapshot requests need a live subscription
    # and IBKR ends a snapshot about 11 seconds later, after our old timeout.
    _tws_request_type(ib, 3)
    return load_tickers()


def _stream_tickers(ib: Any, contracts: list[Any], generic: str = "", wait_s: float = TWS_STREAM_WAIT) -> list[Any]:
    tickers = [ib.reqMktData(contract, generic, False, False) for contract in contracts]
    started = time.time()
    deadline = started + wait_s
    priced = 0
    changed_at = started
    while time.time() < deadline:
        count = sum(1 for ticker in tickers if _ticker_has_price(ticker))
        if tickers and count == len(tickers):
            break
        if count > priced:
            priced = count
            changed_at = time.time()
        elif (
            count > 0
            and time.time() - started >= TWS_OPTION_STREAM_MIN
            and time.time() - changed_at >= TWS_OPTION_STREAM_STALL
        ):
            # Some strikes never print. Keep the IBKR prices that arrived and leave the rest blank.
            break
        ib.sleep(0.2)
    return tickers


def _cancel_tickers(ib: Any, tickers: list[Any] | None) -> None:
    for ticker in tickers or []:
        contract = getattr(ticker, "contract", None)
        if contract is None:
            continue
        try:
            ib.cancelMktData(contract)
        except Exception:  # noqa: BLE001
            pass


def _drop_tws() -> None:
    if _on_tws_thread():
        _drop_tws_locked()
        return
    try:
        _tws_pool.submit(_drop_tws_locked).result(timeout=2.0)
    except Exception:  # noqa: BLE001
        _drop_tws_locked()


def _drop_tws_locked() -> None:
    global _tws_ib
    with _tws_lock:
        if _tws_ib is not None:
            try:
                _tws_ib.disconnect()
            except Exception:  # noqa: BLE001
                pass
        _tws_ib = None


def _tws_status(cfg: ibkr_config.IbkrConfig) -> dict[str, Any]:
    base = {
        "connected": False,
        "authenticated": False,
        "transport": "tws",
        "host": cfg.host,
        "port": cfg.port,
        "scheme": None,
        "label": cfg.label(),
        "clientId": cfg.client_id,
        "detail": "Trader Workstation is not connected. Option quotes are blank.",
        "marketDataStatus": None,
    }
    if _tws_skipped():
        base["detail"] = "Trader Workstation did not answer in time. Option quotes are blank."
        return base
    # A board load can keep the TWS thread busy with delayed quotes. Probing
    # isConnected with a 2 second wait used to disconnect that live session.
    if _tws_job_running() and _tws_ib is not None:
        status_name = _market_data_status
        detail = f"Trader Workstation connected through {cfg.label()}."
        if status_name:
            detail = f"{detail} IBKR data status {status_name}."
            if status_name != "REALTIME":
                detail = f"{detail} This is not labeled live."
        base.update({"connected": True, "authenticated": True, "detail": detail, "marketDataStatus": status_name})
        return base
    try:
        ib = _ensure_tws()
        connected = bool(_run_tws(ib.isConnected, timeout=2.0))
    except Exception as exc:  # noqa: BLE001
        log.info("TWS connect failed: %s", exc)
        if isinstance(exc, TimeoutError):
            if _tws_job_running() and _tws_ib is not None:
                base.update(
                    {
                        "connected": True,
                        "authenticated": True,
                        "detail": f"Trader Workstation connected through {cfg.label()}.",
                    }
                )
                return base
            if not _tws_job_running():
                _note_tws_timeout()
            base["detail"] = "Trader Workstation did not answer in time. Option quotes are blank."
        else:
            _drop_tws()
        return base
    if connected:
        status_name = _market_data_status
        detail = f"Trader Workstation connected through {cfg.label()}."
        if status_name:
            detail = f"{detail} IBKR data status {status_name}."
            if status_name != "REALTIME":
                detail = f"{detail} This is not labeled live."
        base.update({"connected": True, "authenticated": True, "detail": detail, "marketDataStatus": status_name})
        return base
    return base


def _tws_contract(item: Underlying) -> dict[str, Any]:
    _guard_tws_request()
    return _run_tws(lambda: _tws_contract_locked(item))


def _tws_contract_locked(item: Underlying) -> dict[str, Any]:
    from ib_async import Contract

    ib = _ensure_tws_locked()
    details = ib.reqContractDetails(Contract(conId=item.conid, exchange=item.ib_exchange))
    if not details:
        details = ib.reqContractDetails(Contract(conId=item.conid))
    if not details:
        raise RuntimeError("no contract details")
    contract = details[0].contract
    symbol = str(contract.symbol or "").strip()
    if symbol:
        _cache.set(f"ibsym:{item.conid}", symbol, 600)
    return {
        "conid": int(contract.conId),
        "symbol": contract.symbol,
        "exchange": contract.exchange or contract.primaryExchange,
        "listingExchange": contract.primaryExchange,
        "secType": contract.secType,
        "name": details[0].longName,
    }


def _tws_expiries(item: Underlying) -> list[dict[str, Any]]:
    _guard_tws_request()
    return _run_tws(lambda: _tws_expiries_locked(item))


def _tws_expiries_locked(item: Underlying) -> list[dict[str, Any]]:
    ib = _ensure_tws_locked()
    chains = _tws_secdef_locked(ib, item)
    found: dict[str, dict[str, Any]] = {}
    kept = [chain for chain in chains if _keep_chain_exchange(item, str(chain.exchange or ""))]
    if not kept:
        kept = list(chains)
    for chain in kept:
        exchange = str(chain.exchange or "")
        trading_class = str(chain.tradingClass or "").upper()
        weekly = trading_class.endswith("W") or trading_class == item.weekly_class
        for expiry in chain.expirations or []:
            maturity = str(expiry)
            expiry_id = f"{maturity}:{trading_class or ('W' if weekly else 'M')}"
            found[expiry_id] = {
                "id": expiry_id,
                "label": f"{_label_maturity(maturity)} · {'Weekly' if weekly else 'Monthly'}",
                "kind": "weekly" if weekly else "monthly",
                "maturity": maturity,
                "tradingClass": trading_class,
                "month": maturity[:6],
                "multiplier": str(chain.multiplier or ""),
                "exchange": exchange or item.ib_exchange,
                "sortDate": _sort_date(maturity),
            }
    return list(found.values())


def _keep_chain_exchange(item: Underlying, exchange: str) -> bool:
    if not exchange:
        return True
    allowed = {item.ib_exchange, "SMART", "HKFE", "SEHK"}
    return exchange in allowed or item.ib_exchange in exchange


def _secdef_attempts(item: Underlying, qualified: str = "") -> list[tuple[str, str, str]]:
    attempts: list[tuple[str, str, str]] = []
    for symbol in _lookup_symbols(item, qualified):
        attempts.append((symbol, "", item.ib_sec_type))
        if item.kind == "index":
            attempts.append((symbol, item.ib_exchange, "IND"))
            attempts.append((symbol, item.ib_exchange, "FUT"))
    return attempts


def _tws_secdef_locked(ib: Any, item: Underlying) -> list[Any]:
    key = f"secdef:{item.id}:{item.conid}"
    cached = _cache.get(key)
    if cached is not None:
        return cached
    chains: list[Any] = []
    qualified = _qualified_symbol(item)
    if not qualified:
        try:
            _tws_contract_locked(item)
        except Exception as exc:  # noqa: BLE001
            log.info("IBKR underlying symbol %s failed: %s", item.id, exc)
        qualified = _qualified_symbol(item)
    for symbol, fut_exchange, sec_type in _secdef_attempts(item, qualified):
        try:
            found = ib.reqSecDefOptParams(symbol, fut_exchange, sec_type, item.conid)
        except Exception as exc:  # noqa: BLE001
            log.info("IBKR option definition %s %s %s failed: %s", item.id, symbol, sec_type, exc)
            found = []
        if found:
            chains = list(found)
            break
    if chains:
        _cache.set(key, chains, 300)
    return chains


def _tws_chain(item: Underlying, expiry_id: str) -> dict[str, Any]:
    payload = {"rows": [], "asOf": None, "source": "IBKR", "complete": True}
    for payload in _tws_chain_updates(item, expiry_id):
        pass
    return payload


def _tws_chain_locked(item: Underlying, expiry_id: str) -> dict[str, Any]:
    return _tws_chain(item, expiry_id)


def _tws_chain_updates(item: Underlying, expiry_id: str):
    _guard_tws_request()
    chosen = next((row for row in expiries_for(item) if row["id"] == expiry_id), None)
    if chosen is None:
        yield {"rows": [], "asOf": None, "source": "IBKR", "complete": True}
        return
    listed = _run_tws(
        lambda: _listed_contracts_locked(item, chosen),
        timeout=TWS_CHAIN_TIMEOUT,
        soft=True,
    )
    strikes = sorted({float(contract.strike) for contract in listed if getattr(contract, "strike", 0)})
    if not strikes:
        yield {"rows": [], "asOf": None, "source": "IBKR", "complete": True}
        return

    spot = _underlying_spot(item.conid)
    shown = _shown_strikes(strikes, spot)
    if spot is None:
        quote_strikes = set(_quote_window(strikes, _cached_spot(item.conid)))
    else:
        # The displayed window is also the quote window. Strikes outside it are not requested.
        quote_strikes = set(shown)
    quote_contracts = [contract for contract in listed if float(contract.strike) in quote_strikes]
    by_key: dict[tuple[float, str], dict[str, Any]] = {}
    rows = _chain_rows(shown, by_key)
    yield {
        "rows": rows,
        "asOf": datetime.utcnow().isoformat() + "Z",
        "source": "IBKR",
        "complete": False,
        "spot": spot,
        "strikeWindow": spot is not None,
    }
    for start in range(0, len(quote_contracts), 40):
        batch = quote_contracts[start : start + 40]
        snaps = _run_tws(
            lambda batch=batch: _quote_contracts_locked(batch),
            timeout=TWS_CHAIN_TIMEOUT,
            soft=True,
        )
        for contract in batch:
            right = str(contract.right or "").upper()[:1]
            by_key[(float(contract.strike), right)] = snaps.get(int(contract.conId)) or blank_side()
        yield {
            "rows": _chain_rows(shown, by_key),
            "asOf": datetime.utcnow().isoformat() + "Z",
            "source": "IBKR",
            "complete": start + 40 >= len(quote_contracts),
            "spot": spot,
            "strikeWindow": spot is not None,
        }
    if not quote_contracts:
        yield {
            "rows": rows,
            "asOf": datetime.utcnow().isoformat() + "Z",
            "source": "IBKR",
            "complete": True,
            "spot": spot,
            "strikeWindow": spot is not None,
        }


def _chain_rows(strikes: list[float], by_key: dict[tuple[float, str], dict[str, Any]]) -> list[dict[str, Any]]:
    rows = []
    for strike in strikes:
        rows.append(
            {
                "strike": float(strike),
                "call": by_key.get((float(strike), "C")) or blank_side(),
                "put": by_key.get((float(strike), "P")) or blank_side(),
            }
        )
    return rows


def _listed_contracts_locked(item: Underlying, chosen: dict[str, Any]) -> list[Any]:
    key = f"listed:{item.id}:{chosen.get('id')}"
    cached = _cache.get(key)
    if cached:
        return cached
    ib = _ensure_tws_locked()
    # reqSecDefOptParams strike lists are the union of every expiry. A strike
    # that exists on the next weekly can be missing from the chosen monthly,
    # and qualifying that pair returns IBKR error 200.
    listed = _contracts_for_expiry(ib, item, chosen)
    if listed:
        _cache.set(key, listed, 300)
    return listed


def _quote_contracts_locked(contracts: list[Any]) -> dict[int, dict[str, Any]]:
    ib = _ensure_tws_locked()
    return _tws_option_quotes(ib, contracts)


def _expiry_matches(contract_expiry: str, maturity: str) -> bool:
    left = str(contract_expiry or "")
    right = str(maturity or "")
    if not left or not right:
        return False
    return left == right or left.startswith(right) or right.startswith(left)


def _contracts_for_expiry(ib: Any, item: Underlying, chosen: dict[str, Any]) -> list[Any]:
    from ib_async import FuturesOption, Option

    factories = (FuturesOption, Option) if item.kind == "index" else (Option, FuturesOption)
    exchange = str(chosen.get("exchange") or item.ib_exchange)
    trading_class = str(chosen.get("tradingClass") or "")
    multiplier = str(chosen.get("multiplier") or "")
    maturity = str(chosen.get("maturity") or "")
    symbols = _lookup_symbols(item, _qualified_symbol(item), trading_class)
    exchanges = [exchange] if exchange else []
    if item.kind == "stock" and "SMART" not in exchanges:
        exchanges.append("SMART")
    if not exchanges:
        exchanges = [item.ib_exchange]
    previous_timeout = ib.RequestTimeout
    ib.RequestTimeout = max(previous_timeout, 18.0)
    try:
        for factory in factories:
            for symbol in symbols:
                for search_exchange in exchanges:
                    probe = factory(
                        symbol,
                        maturity,
                        exchange=search_exchange,
                        multiplier=multiplier,
                        currency="HKD",
                        tradingClass=trading_class,
                    )
                    try:
                        details = ib.reqContractDetails(probe)
                    except Exception as exc:  # noqa: BLE001
                        log.info("IBKR option list %s %s failed: %s", item.id, maturity, exc)
                        # A timed-out chain lookup must not start another full search.
                        if isinstance(exc, TimeoutError) or "timed out" in str(exc).lower():
                            return []
                        details = []
                    found = []
                    for row in details or []:
                        contract = getattr(row, "contract", None)
                        if contract is None or not getattr(contract, "conId", 0):
                            continue
                        if not _expiry_matches(str(getattr(contract, "lastTradeDateOrContractMonth", "") or ""), maturity):
                            continue
                        if trading_class and str(getattr(contract, "tradingClass", "") or "").upper() not in {"", trading_class}:
                            continue
                        right = str(getattr(contract, "right", "") or "").upper()[:1]
                        if right not in {"C", "P"}:
                            continue
                        found.append(contract)
                    if found:
                        return found
    finally:
        ib.RequestTimeout = previous_timeout
    return []


def _cached_spot(conid: int) -> float | None:
    raw = _cache.get(f"snap:{conid}")
    parsed = quote_from_snapshot(raw if isinstance(raw, dict) else None)
    for key in ("price", "bid", "ask"):
        value = parsed.get(key)
        if isinstance(value, (int, float)):
            return float(value)
    return None


def _underlying_spot(conid: int) -> float | None:
    """Current underlying trade from IBKR. Not an option price.

    Previous close is used only when IBKR returned no current underlying price.
    """
    raw = _cache.get(f"snap:{conid}")
    parsed = quote_from_snapshot(raw if isinstance(raw, dict) else None)
    last = parsed.get("price")
    if isinstance(last, (int, float)) and last > 0:
        return float(last)
    bid = parsed.get("bid")
    ask = parsed.get("ask")
    has_current = any(isinstance(value, (int, float)) and value > 0 for value in (bid, ask))
    previous = parsed.get("previousClose")
    if not has_current and isinstance(previous, (int, float)) and previous > 0:
        return float(previous)
    return None


def _shown_strikes(strikes: list[float], spot: float | None) -> list[float]:
    ordered = sorted(set(strikes))
    if spot is None or spot <= 0:
        return ordered
    low = spot * (1.0 - STRIKE_WINDOW)
    high = spot * (1.0 + STRIKE_WINDOW)
    return [strike for strike in ordered if strike + 1e-9 >= low and strike - 1e-9 <= high]


def _quote_window(strikes: list[float], spot: float | None, width: int = TWS_OPTION_QUOTE_STRIKES) -> list[float]:
    ordered = sorted(set(strikes))
    if not ordered:
        return []
    if spot is None:
        mid = len(ordered) // 2
    else:
        mid = min(range(len(ordered)), key=lambda index: abs(ordered[index] - spot))
    start = max(0, mid - width)
    end = min(len(ordered), mid + width + 1)
    return ordered[start:end]


def prefetch_book_quotes() -> None:
    if ibkr_config.current().transport != "tws":
        return
    link = status()
    if not link.get("connected"):
        return
    try:
        _snapshot([item.conid for item in BOOK], UNDERLYING_FIELDS)
    except Exception as exc:  # noqa: BLE001
        log.info("Book quote prefetch failed: %s", exc)


def _tws_snapshot(conids: list[int]) -> dict[int, dict[str, Any]]:
    _guard_tws_request()
    out: dict[int, dict[str, Any]] = {}
    missing: list[int] = []
    for conid in conids:
        cached = _cache.get(f"snap:{conid}")
        if cached is not None:
            out[conid] = cached
        else:
            missing.append(conid)
    if not missing:
        return out
    fresh = _run_tws(lambda: _tws_snapshot_locked(missing), timeout=TWS_CALL_TIMEOUT + TWS_REQUEST_TIMEOUT)
    for conid, row in fresh.items():
        out[conid] = _cache.set(f"snap:{conid}", row, 8)
    return out


def _tws_snapshot_locked(conids: list[int]) -> dict[int, dict[str, Any]]:
    from ib_async import Contract

    ib = _ensure_tws_locked()
    contracts = [Contract(conId=conid) for conid in conids]
    qualified = ib.qualifyContracts(*contracts)
    for contract in qualified:
        conid = int(getattr(contract, "conId", 0) or 0)
        symbol = str(getattr(contract, "symbol", "") or "").strip()
        if conid and symbol:
            _cache.set(f"ibsym:{conid}", symbol, 600)
    live = [contract for contract in qualified if getattr(contract, "conId", 0)]
    tickers = _prefer_live_or_delayed(ib, lambda: _stream_tickers(ib, live) if live else [])
    out: dict[int, dict[str, Any]] = {}
    for ticker in tickers:
        conid = int(ticker.contract.conId)
        last = _clean_float(ticker.last)
        bid = _clean_float(ticker.bid)
        ask = _clean_float(ticker.ask)
        status_name = status_from_tws(getattr(ticker, "marketDataType", None))
        _remember_status(status_name)
        out[conid] = {
            "31": last,
            "84": bid,
            "86": ask,
            "82": None,
            "83": None,
            "70": _clean_float(ticker.high),
            "71": _clean_float(ticker.low),
            "87": _clean_float(ticker.volume),
            "7295": _clean_float(ticker.open),
            "7741": _clean_float(ticker.close),
            "6509": None,
            "marketDataType": getattr(ticker, "marketDataType", None),
        }
    _cancel_tickers(ib, tickers)
    return out


def _tws_option_quotes(ib: Any, contracts: list[Any]) -> dict[int, dict[str, Any]]:
    out: dict[int, dict[str, Any]] = {}
    # Delayed IBKR streams allow generic ticks 101 and 106. Tick 100 can
    # reject a delayed option request, which would leave bid and ask blank.
    generic = "101,106" if _market_data_status in {"DELAYED", "FROZEN_DELAYED"} else "100,101,106"

    def load_option_tickers():
        loaded = []
        for start in range(0, len(contracts), 40):
            batch = contracts[start : start + 40]
            loaded.extend(_stream_tickers(ib, batch, generic, wait_s=TWS_OPTION_STREAM_WAIT))
        return loaded

    tickers = _prefer_live_or_delayed(ib, load_option_tickers)
    for ticker in tickers:
        conid = int(ticker.contract.conId)
        right = str(ticker.contract.right or "").upper()[:1]
        oi = ticker.callOpenInterest if right == "C" else ticker.putOpenInterest
        iv = None
        greeks = ticker.modelGreeks or ticker.bidGreeks or ticker.askGreeks or ticker.lastGreeks
        if greeks is not None:
            iv = _clean_float(getattr(greeks, "impliedVol", None))
        volume = _clean_float(ticker.volume)
        status_name = status_from_tws(getattr(ticker, "marketDataType", None))
        _remember_status(status_name)
        out[conid] = {
            "bid": _clean_float(ticker.bid),
            "ask": _clean_float(ticker.ask),
            "last": _clean_float(ticker.last),
            "volume": None if volume is None else int(volume),
            "openInterest": None if _clean_float(oi) is None else int(oi),
            "impliedVolatility": None if iv is None else (iv * 100.0 if 0 < iv <= 1 else iv),
            "marketDataStatus": status_name,
        }
    for contract in contracts:
        try:
            ib.cancelMktData(contract)
        except Exception:  # noqa: BLE001
            pass
    return out


def _clean_float(value: Any) -> float | None:
    if value is None:
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    if math.isnan(number) or math.isinf(number):
        return None
    # IB uses -1 for a missing bid/ask/last.
    if number < 0:
        return None
    return number


def book_quotes() -> list[dict[str, Any]]:
    return [quote_for(item) for item in BOOK]
