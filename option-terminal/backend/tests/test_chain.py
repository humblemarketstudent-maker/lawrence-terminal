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
