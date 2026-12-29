from app.ibkr_config import defaults
from app.ibkr_parse import quote_from_snapshot, status_from_availability, status_from_tws


def test_default_connection_is_tws_paper(monkeypatch):
    monkeypatch.delenv("IBKR_TRANSPORT", raising=False)
    monkeypatch.delenv("IBKR_PORT", raising=False)
    monkeypatch.delenv("IBKR_HOST", raising=False)
    cfg = defaults()
    assert cfg.transport == "tws"
    assert cfg.host == "127.0.0.1"
    assert cfg.port == 7497


def test_ibkr_market_data_status_names():
    assert status_from_tws(1) == "REALTIME"
    assert status_from_tws(2) == "FROZEN"
    assert status_from_tws(3) == "DELAYED"
    assert status_from_tws(4) == "FROZEN_DELAYED"
    assert status_from_availability("R") == "REALTIME"
    assert status_from_availability("D") == "DELAYED"
    assert status_from_availability("Z") == "FROZEN"
    assert status_from_availability("Y") == "FROZEN_DELAYED"


def test_delayed_snapshot_is_not_marked_realtime():
    parsed = quote_from_snapshot({"31": "12.5", "6509": "D", "84": "12.4", "86": "12.6"})
    assert parsed["price"] == 12.5
    assert parsed["bid"] == 12.4
    assert parsed["ask"] == 12.6
    assert parsed["marketDataStatus"] == "DELAYED"


def test_realtime_snapshot_keeps_price_and_status():
    parsed = quote_from_snapshot({"31": "12.5", "6509": "R", "marketDataType": 1})
    assert parsed["price"] == 12.5
    assert parsed["marketDataStatus"] == "REALTIME"
