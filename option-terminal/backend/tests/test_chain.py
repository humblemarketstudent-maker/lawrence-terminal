from app import ibkr
from app.ibkr_parse import parse_iv, parse_last, quote_from_snapshot, side_from_snapshot
from app.service import board, options_for
from app.symbols import resolve


def test_missing_ibkr_fields_stay_blank():
    side = side_from_snapshot({"84": "", "86": None, "31": "C12.5", "87": "", "7638": "256", "7633": "22.0"})
    assert side["bid"] is None
    assert side["ask"] is None
    assert side["last"] is None
    assert side["volume"] is None
    assert side["openInterest"] == 256
    assert side["impliedVolatility"] == 22.0


def test_prior_close_prefix_is_not_treated_as_last():
    price, prefix = parse_last("C401.2")
    assert price == 401.2
    assert prefix == "C"
    quote = quote_from_snapshot({"31": "C401.2", "7741": ""})
    assert quote["price"] is None
    assert quote["previousClose"] == 401.2


def test_iv_decimal_ratio_becomes_percent_and_missing_stays_missing():
    assert parse_iv(None) is None
    assert parse_iv("") is None
    assert parse_iv("0.255") == 25.5
    assert parse_iv("31.2") == 31.2


def test_disconnected_board_blanks_quotes_and_does_not_use_hkex_options(monkeypatch):
    monkeypatch.setattr(
        "app.service.ibkr.status",
        lambda force=False: {
            "connected": False,
            "detail": "IBKR disconnected. Client Portal Gateway at 127.0.0.1:5000 is not reachable. Option quotes are blank.",
            "transport": "cpgateway",
            "host": "127.0.0.1",
            "port": 5000,
        },
    )
    monkeypatch.setattr(
        "app.ibkr.status",
        lambda force=False: {
            "connected": False,
            "detail": "IBKR disconnected. Client Portal Gateway at 127.0.0.1:5000 is not reachable. Option quotes are blank.",
            "transport": "cpgateway",
            "host": "127.0.0.1",
            "port": 5000,
        },
    )

    def boom(*_args, **_kwargs):
        raise AssertionError("HKEX option quotes must not be used")

    monkeypatch.setattr("app.hkex.option_chain", boom)
    monkeypatch.setattr("app.hkex.option_expiries", boom)
    monkeypatch.setattr("app.hkex.weekly_option_expiries", boom)

    payload = board()
    assert payload["ibkr"]["connected"] is False
    assert len(payload["panels"]) == 8
    for panel in payload["panels"]:
        assert panel["quote"]["price"] is None
        assert panel["quote"]["status"] == "unavailable"
        assert panel["options"]["available"] is False
        assert panel["options"]["rows"] == []
        assert panel["options"]["expiries"] == []
        assert panel["options"]["reason"]
        assert panel["underlying"]["conid"]


def test_connected_chain_keeps_blank_ibkr_fields(monkeypatch):
    item = resolve("700")
    assert item is not None
    monkeypatch.setattr("app.service.ibkr.status", lambda force=False: {"connected": True, "detail": "IBKR connected"})
    monkeypatch.setattr(
        "app.service.ibkr.expiries_for",
        lambda _item: [
            {"id": "20261230:TCH", "label": "30-Dec-26 · Monthly", "kind": "monthly"},
            {"id": "20261231:TCHW", "label": "31-Dec-26 · Weekly", "kind": "weekly"},
        ],
    )
    monkeypatch.setattr(
        "app.service.ibkr.chain_for",
        lambda _item, _expiry: {
            "asOf": "2026-12-28T08:00:00Z",
            "rows": [
                {
                    "strike": 360.0,
                    "call": {
                        "bid": 1.15,
                        "ask": 1.3,
                        "last": None,
                        "volume": 10,
                        "openInterest": None,
                        "impliedVolatility": 27.0,
                    },
                    "put": {
                        "bid": None,
                        "ask": None,
                        "last": None,
                        "volume": None,
                        "openInterest": None,
                        "impliedVolatility": None,
                    },
                }
            ],
        },
    )
    payload = options_for(item, "20261231:TCHW")
    assert payload["available"] is True
    assert payload["expiry"]["kind"] == "weekly"
    assert payload["source"] == "IBKR"
    assert payload["rows"][0]["call"]["last"] is None
    assert payload["rows"][0]["call"]["openInterest"] is None
    assert payload["rows"][0]["put"]["impliedVolatility"] is None


def test_hong_kong_option_exchanges_are_kept():
    hsi = resolve("HSI")
    tencent = resolve("700")
    assert hsi is not None and tencent is not None
    assert ibkr._keep_chain_exchange(hsi, "HKFE")
    assert ibkr._keep_chain_exchange(tencent, "SEHK")
    assert ibkr._keep_chain_exchange(tencent, "SMART")
    assert ibkr._keep_chain_exchange(tencent, "")


def test_quote_window_uses_ibkr_strikes_only():
    strikes = [100.0, 110.0, 120.0, 130.0, 140.0]
    assert ibkr._quote_window(strikes, 121.0, width=1) == [110.0, 120.0, 130.0]
    assert ibkr._quote_window(strikes, None, width=1) == [110.0, 120.0, 130.0]


def test_expiry_match_keeps_the_chosen_day_only():
    assert ibkr._expiry_matches("20261230", "20261230")
    assert ibkr._expiry_matches("202612", "20261230")
    assert not ibkr._expiry_matches("20261231", "20261230")


class _Listed:
    def __init__(self, contract):
        self.contract = contract


class _ExpiryBook:
    """IBKR lists monthly Alibaba strikes on 30 Dec and weekly strikes on 31 Dec."""

    RequestTimeout = 8.0

    def __init__(self):
        self.requests = []

    def reqContractDetails(self, contract):
        from ib_async import Option

        self.requests.append(contract)
        if float(getattr(contract, "strike", 0) or 0):
            raise AssertionError("chain lookup must not qualify a guessed strike")
        expiry = str(contract.lastTradeDateOrContractMonth or "")
        trading_class = str(contract.tradingClass or "").upper()
        if expiry == "20261230" and trading_class == "ALB":
            strikes = (67.5, 70.0, 72.5, 75.0)
        elif expiry == "20261231" and trading_class == "ALB":
            strikes = (68.0, 69.0, 70.0, 71.0, 72.0, 73.0, 74.0)
        else:
            return []
        rows = []
        conid = 1000
        for strike in strikes:
            for right in ("C", "P"):
                conid += 1
                rows.append(
                    _Listed(
                        Option(
                            "9988",
                            expiry,
                            strike,
                            right,
                            "SEHK",
                            multiplier="500",
                            currency="HKD",
                            tradingClass="ALB",
                            conId=conid,
                        )
                    )
                )
        return rows


def test_monthly_chain_does_not_use_weekly_only_strikes(monkeypatch):
    item = resolve("9988")
    assert item is not None
    chosen = {
        "id": "20261230:ALB",
        "label": "30-Dec-26 · Monthly",
        "kind": "monthly",
        "maturity": "20261230",
        "tradingClass": "ALB",
        "exchange": "SEHK",
        "multiplier": "500",
    }
    book = _ExpiryBook()
    quoted = []

    def fake_quotes(_ib, contracts):
        quoted.extend(contracts)
        return {
            int(contract.conId): {
                "bid": 1.2,
                "ask": 1.4,
                "last": None,
                "volume": None,
                "openInterest": None,
                "impliedVolatility": None,
            }
            for contract in contracts
        }

    monkeypatch.setattr(ibkr, "expiries_for", lambda _item: [chosen])
    monkeypatch.setattr(ibkr, "_ensure_tws_locked", lambda: book)
    monkeypatch.setattr(ibkr, "_cached_spot", lambda _conid: 70.0)
    monkeypatch.setattr(ibkr, "_tws_option_quotes", fake_quotes)

    payload = ibkr._tws_chain_locked(item, "20261230:ALB")
    strikes = [row["strike"] for row in payload["rows"]]
    assert strikes == [67.5, 70.0, 72.5, 75.0]
    assert 68.0 not in strikes
    assert 69.0 not in strikes
    assert quoted
    assert all(str(contract.lastTradeDateOrContractMonth) == "20261230" for contract in quoted)
    assert all(float(contract.strike) in {67.5, 70.0, 72.5, 75.0} for contract in quoted)
    assert book.requests
    assert all(not float(getattr(request, "strike", 0) or 0) for request in book.requests)
    atm = next(row for row in payload["rows"] if row["strike"] == 70.0)
    assert atm["call"]["bid"] == 1.2
    assert atm["call"]["ask"] == 1.4
    assert atm["put"]["last"] is None


def test_empty_expiries_are_not_cached(monkeypatch):
    item = resolve("HSI")
    assert item is not None
    ibkr.reset_status()
    monkeypatch.setattr(ibkr, "status", lambda force=False: {"connected": True, "transport": "tws", "host": "127.0.0.1", "port": 7497})
    monkeypatch.setattr(ibkr.ibkr_config, "current", lambda: ibkr.ibkr_config.IbkrConfig(transport="tws", host="127.0.0.1", port=7497, client_id=19))
    calls = {"n": 0}

    def fake_expiries(_item):
        calls["n"] += 1
        return []

    monkeypatch.setattr(ibkr, "_tws_expiries", fake_expiries)
    assert ibkr.expiries_for(item) == []
    assert ibkr.expiries_for(item) == []
    assert calls["n"] == 2
