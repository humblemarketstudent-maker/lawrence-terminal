"""Chart and quote-page parsers. These are the paths that still work when quoteSummary is empty."""

from __future__ import annotations

from app.schemas import Quote
from app.services.yahoo_public import (
    attach_market_cap,
    market_cap_from_quote_page,
    parse_quote_page,
    parse_timeseries_latest,
    quote_from_chart,
    session_change,
)


def test_session_change_uses_the_prior_bar_when_it_matches_the_full_day_change():
    previous, change = session_change(7085.75, [7197.25, 6935.0, 7085.75], 150.75)
    assert previous == 6935.0
    assert abs(change - 150.75) < 1e-9


def test_session_change_uses_fullday_change_when_history_has_only_the_live_bar():
    previous, change = session_change(441.25, [441.25], -3.35)
    assert abs(previous - 444.6) < 1e-9
    assert abs(change - (-3.35)) < 1e-9


def test_session_change_leaves_the_change_blank_when_neither_source_exists():
    previous, change = session_change(100.0, [100.0], None)
    assert previous is None
    assert change is None


def test_chart_quote_keeps_the_last_price_without_a_previous_close():
    result = {
        "meta": {
            "instrumentType": "FUTURE",
            "shortName": "E-Mini S&P 500 Dec 26",
            "regularMarketPrice": 7084.0,
            "currency": "USD",
            "exchangeName": "CME",
            "regularMarketVolume": 1000,
            "regularMarketTime": 10**10,
        },
        "indicators": {"quote": [{"close": [7084.0]}]},
    }
    quote = quote_from_chart("ES=F", result, futures_only=True)
    assert quote is not None
    assert quote.price == 7084.0
    assert quote.change is None
    assert quote.previousClose is None
    assert quote_from_chart("ES=F", {"meta": {"instrumentType": "EQUITY", "regularMarketPrice": 1, "regularMarketTime": 10**10}}, futures_only=True) is None


def test_quote_page_reads_the_embedded_fundamentals():
    html = (
        r'\"forwardPE\":{\"raw\":32.400333,\"fmt\":\"32.40\"},'
        r'\"priceToBook\":{\"raw\":44.41333,\"fmt\":\"44.41\"},'
        r'\"sector\":\"Technology\",\"industry\":\"Consumer Electronics\",'
        r'\"longBusinessSummary\":\"Apple Inc. designs smartphones.\"'
    )
    fields = parse_quote_page(html)
    assert fields["forwardPE"] == 32.400333
    assert fields["priceToBook"] == 44.41333
    assert fields["sector"] == "Technology"
    assert fields["industry"] == "Consumer Electronics"
    assert fields["longBusinessSummary"].startswith("Apple Inc.")


def test_quote_page_uses_the_headline_cap_not_a_half_size_or_peer_figure():
    # LICI.NS. The header says 5.212T. A related raw figure of half that size must not win.
    html = (
        '<fin-streamer data-value="5.212T" data-field="marketCap"></fin-streamer>'
        r'\"marketCap\":{\"raw\":2605899055104,\"fmt\":\"2.606T\"},'
        r'\"bid\":{\"raw\":412},\"ask\":{\"raw\":412.2},\"marketCap\":{\"raw\":5211798110208,\"fmt\":\"5.212T\"}'
    )
    assert market_cap_from_quote_page(html, "LICI.NS") == 5211798110208
    blank = (
        '<fin-streamer data-value="--" data-field="marketCap"></fin-streamer>'
        r'\"symbol\":\"META\",\"marketCap\":{\"raw\":1757006921728,\"fmt\":\"1.757T\"}'
    )
    assert market_cap_from_quote_page(blank, "600519.SS") is None
    assert market_cap_from_quote_page(blank, "RELIANCE.NS") is None


def test_quote_page_reads_market_cap_for_the_symbol_and_leaves_london_in_pounds():
    apple = (
        r'\"symbol\":\"AAPL\",\"quoteType\":\"EQUITY\",'
        r'\"askSize\":{\"raw\":0},\"marketCap\":{\"raw\":4921323159552,\"fmt\":\"4.921T\"}'
    )
    assert market_cap_from_quote_page(apple, "AAPL") == 4921323159552
    assert parse_quote_page(apple, "AAPL")["marketCap"] == 4921323159552
    # The stats block has no symbol beside it. The raw figure is pounds, not pence.
    hsbc = r'\"bid\":{\"raw\":1218.2},\"ask\":{\"raw\":1218.4},\"marketCap\":{\"raw\":207995158528,\"fmt\":\"208B\"}'
    assert market_cap_from_quote_page(hsbc, "HSBA.L") == 207995158528
    peer = (
        r'\"symbol\":\"META\",\"exchangeTimezoneName\":\"America/New_York\",'
        r'\"marketCap\":{\"raw\":1757006921728,\"fmt\":\"1.757T\"}'
    )
    assert market_cap_from_quote_page(peer, "600519.SS") is None
    assert "marketCap" not in parse_quote_page(peer, "600519.SS")


def test_cached_page_cap_is_attached_to_a_live_quote_that_omitted_it():
    from app.services.terminal import Terminal

    desk = Terminal()
    blank = Quote(
        symbol="AAPL",
        name="Apple",
        label="AAPL US",
        assetClass="equity",
        currency="USD",
        exchange="NMS",
        price=338.0,
        status="ok",
        sample=False,
        asOf="2026-12-14T00:00:00+00:00",
    )
    desk.cache.set("q:AAPL", blank, 60)
    desk.cache.set("mcap:AAPL", 4921323159552, 21600)
    assert desk.best_quote("AAPL").marketCap == 4921323159552
    half = blank.model_copy(update={"symbol": "LICI.NS", "marketCap": 2605899055104})
    desk.cache.set("q:LICI.NS", half, 60)
    desk.cache.set("mcap:LICI.NS", {"source": "page", "cap": 5211798110208}, 21600)
    assert desk.best_quote("LICI.NS").marketCap == 5211798110208
    desk.cache.set("mcap:HSBA.L", 0, 21600)
    london = blank.model_copy(update={"symbol": "HSBA.L", "currency": "GBP", "marketCap": None})
    desk.cache.set("q:HSBA.L", london, 60)
    assert desk.best_quote("HSBA.L").marketCap is None


def test_attach_market_cap_fills_a_blank_quote_and_does_not_invent_one():
    quote = Quote(
        symbol="AAPL",
        name="Apple",
        label="AAPL US",
        assetClass="equity",
        currency="USD",
        exchange="NMS",
        price=338.0,
        status="ok",
        sample=False,
        asOf="2026-12-14T00:00:00+00:00",
    )
    filled = attach_market_cap(quote, 4921323159552)
    assert filled.marketCap == 4921323159552
    assert filled.price == 338.0
    assert attach_market_cap(filled, 1).marketCap == 4921323159552
    assert attach_market_cap(quote, None).marketCap is None
    london = quote.model_copy(update={"symbol": "HSBA.L", "currency": "GBP"})
    assert attach_market_cap(london, 207995158528).marketCap == 207995158528


def test_timeseries_keeps_the_latest_forward_pe_and_book_value():
    payload = {
        "timeseries": {
            "result": [
                {
                    "trailingForwardPeRatio": [
                        {"asOfDate": "2026-11-18", "reportedValue": {"raw": 30.0}},
                        {"asOfDate": "2026-11-20", "reportedValue": {"raw": 35.8423}},
                    ],
                    "trailingPbRatio": [
                        {"asOfDate": "2026-11-20", "reportedValue": {"raw": 44.41084}},
                    ],
                }
            ]
        }
    }
    assert parse_timeseries_latest(payload) == {"forwardPE": 35.8423, "priceToBook": 44.41084}
