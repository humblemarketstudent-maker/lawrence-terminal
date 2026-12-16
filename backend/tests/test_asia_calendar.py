"""Asia-Pacific calendar rows come only from a parsed public feed."""

from app.schemas import EcoEvent
from app.services.asia_calendar import SOURCE, parse_asia_calendar
from app.services.macro import build_eco


def test_parse_keeps_major_asia_prints_and_drops_the_rest():
    rows = [
        {"title": "Cash Rate", "country": "AUD", "date": "2026-12-07T22:30:00-05:00", "impact": "High", "forecast": "4.85%", "previous": "4.85%"},
        {"title": "CPI y/y", "country": "CNY", "date": "2026-12-08T20:30:00-05:00", "impact": "Low", "forecast": "0.6%", "previous": "0.7%"},
        {"title": "Final GDP q/q", "country": "JPY", "date": "2026-12-07T18:50:00-05:00", "impact": "Low", "forecast": "0.0%", "previous": "0.0%"},
        {"title": "Nonfarm Payrolls", "country": "USD", "date": "2026-12-08T08:30:00-05:00", "impact": "High", "forecast": "100k", "previous": "80k"},
        {"title": "Visitor Arrivals m/m", "country": "NZD", "date": "2026-12-09T16:45:00-05:00", "impact": "Low", "forecast": "", "previous": "2.6%"},
        {"title": "Bank Holiday", "country": "JPY", "date": "2026-12-10T00:00:00-05:00", "impact": "Holiday", "forecast": "", "previous": ""},
        {"title": "CPI", "country": "HKD", "date": "not-a-date", "impact": "High", "forecast": "1", "previous": "1"},
    ]
    events = parse_asia_calendar(rows)
    assert [event.region for event in events] == ["Japan", "Australia", "China"]
    cash = events[1]
    assert cash.event == "Cash Rate"
    assert cash.date == "2026-12-08"
    assert cash.time == "11:30 HKT"
    assert cash.sourceTime == "22:30 UTC-5"
    assert cash.source == SOURCE
    assert cash.area == "ASIA"
    assert cash.category == "RATES"
    assert cash.consensus is None
    assert cash.actual is None
    assert cash.consensusText == "4.85%"
    assert cash.priorText == "4.85%"
    assert cash.actualText is None
    china = events[2]
    assert china.event == "CPI y/y"
    assert china.date == "2026-12-09"
    assert china.time == "09:30 HKT"
    assert china.category == "CPI"
    assert china.importance == "medium"
    assert all(event.source == "Forex Factory" for event in events)
    assert all("Bloomberg" not in (event.source or "") and "Reuters" not in (event.source or "") for event in events)


def test_build_eco_keeps_the_us_calendar_and_appends_asia():
    asia = [
        EcoEvent(
            id="asia-test",
            date="2026-12-09",
            time="09:30 HKT",
            region="China",
            event="CPI y/y",
            category="CPI",
            importance="medium",
            unit="",
            area="ASIA",
            source=SOURCE,
            consensusText="0.6%",
            priorText="0.7%",
        )
    ]
    board = build_eco({}, sample_macro=True, asia_events=asia, asia_note="Asia note.")
    regions = {event.region for event in board.events}
    assert "US" in regions
    assert "China" in regions
    assert "EA" in regions
    china = next(event for event in board.events if event.region == "China")
    assert china.consensus is None
    assert china.consensusSample is False
    assert "Asia note." in board.note
    us = next(event for event in board.events if event.event == "CPI YoY" and event.region == "US")
    assert us.area == "US"
    assert us.source == "Desk calendar"


def test_tradingview_rows_cover_asia_and_are_labelled_tradingview():
    from app.services.asia_calendar import TV_SOURCE, parse_tradingview_calendar

    rows = [
        {"title": "Inflation Rate YoY", "country": "HK", "date": "2026-12-21T08:30:00.000Z", "importance": -1, "forecast": None, "actual": None, "previous": 1.2, "unit": "%", "period": "Nov. 2026"},
        {"title": "Interest Rate Decision", "country": "TW", "date": "2026-12-17T08:00:00.000Z", "importance": -1, "forecast": 2.125, "actual": None, "previous": 2, "unit": "%"},
        {"title": "Balance of Trade", "country": "JP", "date": "2026-12-15T23:50:00.000Z", "importance": 1, "forecast": -602.1, "actual": -1217, "previous": -480.7, "unit": "¥", "scale": "B"},
        {"title": "Visitor Arrivals", "country": "HK", "date": "2026-12-16T08:30:00.000Z", "importance": -1},
        {"title": "CPI YoY", "country": "US", "date": "2026-12-16T13:30:00.000Z", "importance": 1},
        {"title": "GDP", "country": "CN", "date": "bad", "importance": 1},
    ]
    events = parse_tradingview_calendar(rows)
    assert [(e.region, e.event) for e in events] == [
        ("Japan", "Balance of Trade"),
        ("Taiwan", "Interest Rate Decision"),
        ("Hong Kong", "Inflation Rate YoY (Nov. 2026)"),
    ]
    trade = events[0]
    assert trade.date == "2026-12-16" and trade.time == "07:50 HKT"
    assert trade.importance == "high"
    assert (trade.consensusText, trade.actualText, trade.priorText) == ("-602.1 ¥ B", "-1217 ¥ B", "-480.7 ¥ B")
    assert events[1].consensusText == "2.125%"
    assert events[2].consensusText is None and events[2].priorText == "1.2%"
    assert all(e.source == TV_SOURCE == "TradingView" and e.area == "ASIA" for e in events)


def test_failed_refresh_keeps_last_good_download(tmp_path, monkeypatch):
    import asyncio

    from app.services import asia_calendar as mod

    monkeypatch.setattr(mod, "CACHE_PATH", str(tmp_path / "asia.json"))

    async def boom(client):
        raise RuntimeError("429")

    monkeypatch.setattr(mod, "_fetch_tradingview", boom)
    monkeypatch.setattr(mod, "_fetch_forex_factory", boom)
    empty = asyncio.run(mod.fetch_asia_calendar())
    assert empty["events"] == [] and empty["ok"] is False

    good = mod.parse_tradingview_calendar(
        [{"title": "GDP Growth Rate QoQ", "country": "NZ", "date": "2026-12-16T21:45:00.000Z", "importance": 0, "unit": "%"}]
    )

    async def ok(client):
        return good

    monkeypatch.setattr(mod, "_fetch_tradingview", ok)
    fresh = asyncio.run(mod.fetch_asia_calendar())
    assert fresh["ok"] is True and len(fresh["events"]) == 1

    monkeypatch.setattr(mod, "_fetch_tradingview", boom)
    kept = asyncio.run(mod.fetch_asia_calendar())  # disk copy, e.g. after a restart
    assert len(kept["events"]) == 1 and kept["events"][0].region == "New Zealand"
    assert "last successful download" in kept["note"]
    kept_mem = asyncio.run(mod.fetch_asia_calendar(fresh))
    assert kept_mem["events"] == fresh["events"]
