from app.hkex import _side
from app.service import merge_expiries, options_for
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
    monkeypatch.setattr("app.service.hkex.weekly_option_expiries", boom)
    payload = options_for(item)
    assert payload["available"] is False
    assert payload["rows"] == []
    assert "unavailable" in (payload["reason"] or "").lower()
    assert "Tencent" in (payload["reason"] or "")


def test_weekly_expiries_are_merged_in_date_order_and_labeled():
    merged = merge_expiries(
        [
            {"id": "122026", "label": "Dec-26"},
            {"id": "012027", "label": "Jan-27"},
            {"id": "122031", "label": "Dec-31"},
        ],
        [
            {"id": "31122026", "label": "31-Dec-26"},
            {"id": "08012027", "label": "08-Jan-27"},
        ],
    )
    assert [row["id"] for row in merged] == ["122026", "31122026", "08012027", "012027", "122031"]
    assert [row["kind"] for row in merged] == ["monthly", "weekly", "weekly", "monthly", "monthly"]
    assert merged[1]["label"] == "31-Dec-26 W"
    assert merged[2]["label"] == "08-Jan-27 W"
    assert merged[4]["label"] == "Dec-31"
    assert merged[4]["kind"] == "monthly"


def test_weekly_chain_uses_weekly_hkats_code(monkeypatch):
    item = resolve("700")
    assert item is not None
    seen: dict[str, str] = {}

    monkeypatch.setattr(
        "app.service.hkex.option_expiries",
        lambda _ats: [{"id": "122026", "label": "Dec-26"}],
    )
    monkeypatch.setattr(
        "app.service.hkex.weekly_option_expiries",
        lambda _ats: [{"id": "31122026", "label": "31-Dec-26"}],
    )

    def fake_chain(ats, expiry_id):
        seen["ats"] = ats
        seen["expiry"] = expiry_id
        return {
            "asOf": "28/12/2026 15:59",
            "rows": [
                {
                    "strike": 360.0,
                    "call": {
                        "bid": 1.15,
                        "ask": 1.3,
                        "last": 1.15,
                        "volume": 10,
                        "openInterest": 20,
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
        }

    monkeypatch.setattr("app.service.hkex.option_chain", fake_chain)
    payload = options_for(item, "31122026")
    assert seen == {"ats": "TCHW", "expiry": "31122026"}
    assert payload["available"] is True
    assert payload["expiry"]["kind"] == "weekly"
    assert payload["expiry"]["label"] == "31-Dec-26 W"
    assert payload["rows"][0]["put"]["bid"] is None


def test_missing_weekly_chain_is_reported_unavailable(monkeypatch):
    item = resolve("HSI")
    assert item is not None
    monkeypatch.setattr(
        "app.service.hkex.option_expiries",
        lambda _ats: [{"id": "122026", "label": "Dec-26"}],
    )
    monkeypatch.setattr(
        "app.service.hkex.weekly_option_expiries",
        lambda _ats: [{"id": "08012027", "label": "08-Jan-27"}],
    )
    monkeypatch.setattr(
        "app.service.hkex.option_chain",
        lambda _ats, _expiry: {"asOf": None, "rows": []},
    )
    payload = options_for(item, "08012027")
    assert payload["available"] is False
    assert payload["rows"] == []
    assert payload["expiries"][1]["kind"] == "weekly"
    assert "weekly" in (payload["reason"] or "").lower()
    assert "08-Jan-27 W" in (payload["reason"] or "")
