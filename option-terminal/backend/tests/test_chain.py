from app.hkex import _side
from app.service import options_for
from app.symbols import resolve


def test_option_side_does_not_invent_missing_fields():
    side = _side({"bd": "", "as": "", "ls": "", "vo": "", "oi": "256", "iv": "22.0"})
    assert side["bid"] is None
    assert side["ask"] is None
    assert side["last"] is None
    assert side["volume"] is None
    assert side["openInterest"] == 256
    assert side["impliedVolatility"] == 22.0


def test_missing_hkex_chain_is_reported_unavailable(monkeypatch):
    item = resolve("700")
    assert item is not None

    def boom(_ats):
        raise RuntimeError("feed down")

    monkeypatch.setattr("app.service.hkex.option_expiries", boom)
    payload = options_for(item)
    assert payload["available"] is False
    assert payload["rows"] == []
    assert "unavailable" in (payload["reason"] or "").lower()
    assert "Tencent" in (payload["reason"] or "")
