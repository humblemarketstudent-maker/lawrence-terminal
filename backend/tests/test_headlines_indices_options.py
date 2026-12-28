"""Headline source labels, cash index monitor, and option-chain gaps."""

from app.book import _decorate_news, _detect_source
from app.services.indices import INDEX_SPECS, OMITTED, build_index_monitor, index_symbols
from app.services.news import GLOBAL_FEEDS, _host_matches, company_aliases, headline_matches_symbol, related_listings
from app.services.options_chain import chain_from_payload, empty_chain
from app.schemas import Quote
from app.symbols import DEFAULT_WATCHLIST, normalize_symbol


def test_new_headline_feeds_are_labeled_and_host_checked():
    labels = {source for source, _url, _hosts, _summary in GLOBAL_FEEDS}
    assert {"REUTERS", "BLOOMBERG", "WSJ", "YAHOO", "NIKKEI", "SCMP", "RTHK", "HKMA", "FT"} <= labels
    assert _host_matches("https://asia.nikkei.com/politics/example", ("asia.nikkei.com", "nikkei.com"))
    assert not _host_matches("https://www.reuters.com/world/asia", ("asia.nikkei.com", "nikkei.com"))
    assert _detect_source("Chip curbs", "https://asia.nikkei.com/business/example", "NIKKEI") == "NIKKEI"
    assert _detect_source("HKMA tender", "https://www.hkma.gov.hk/eng/news", "HKMA") == "HKMA"
    assert _detect_source("Markets", "https://www.ft.com/content/abc", "FT") == "FT"
    assert _detect_source("A Bloomberg story", "https://www.bloomberg.com/news", "BLOOMBERG") == "BLOOMBERG"


def test_missing_feed_time_is_not_invented():
    items = _decorate_news(
        [{"headline": "Nikkei Asia headline", "source": "NIKKEI", "url": "https://asia.nikkei.com/x", "publishedAt": "", "summary": ""}],
        sample=False,
    )
    assert items[0].source == "NIKKEI"
    assert items[0].publishedAt == ""
    assert items[0].summary == "Nikkei Asia headline"


def test_index_monitor_keeps_asia_and_does_not_invent_levels():
    symbols = index_symbols()
    assert "^HSI" in symbols and "^N225" in symbols and "000001.SS" in symbols
    assert "^HSTECH" not in symbols
    assert any(symbol == "^HSTECH" for symbol, _reason in OMITTED)
    quote = Quote(
        symbol="^HSI",
        name="Hang Seng",
        label="HSI Index",
        assetClass="index",
        currency="HKD",
        exchange="INDEX",
        price=22383.55,
        change=-313.86,
        changePct=-1.38,
        previousClose=22697.41,
        status="ok",
        sample=False,
        asOf="2026-12-28T09:00:00+00:00",
    )
    board = build_index_monitor({"^HSI": quote}, attempted=set(symbols), live=True)
    hang = next(row for row in board.rows if row.symbol == "^HSI")
    nikkei = next(row for row in board.rows if row.symbol == "^N225")
    assert hang.price == 22383.55
    assert hang.change == -313.86
    assert nikkei.price is None
    assert nikkei.status == "unavailable"
    assert any(row.region == "Asia" for row in board.rows)
    assert "^HSI" in DEFAULT_WATCHLIST


def test_stock_news_matches_company_and_related_listing_not_the_desk_stream():
    assert "BABA" in related_listings("9988.HK")
    assert "Alibaba" in company_aliases("9988.HK")
    assert headline_matches_symbol("Alibaba (BABA) Keeps Making News. Can It Cover the AI Bill?", "9988.HK")
    assert headline_matches_symbol("Apple Is Up 27.5% in 2026. Its January Report Must Show the Memory Squeeze Is Peaking", "AAPL")
    assert headline_matches_symbol("Tencent Stock Climbs as It Buys Back HK$636 Million of Shares in a Day", "0700.HK")
    assert not headline_matches_symbol("U.S. Cruise Stocks Fall in Early Extended Hours After Cuba Strike", "9988.HK")
    assert not headline_matches_symbol("Gold Edges Lower as Investors Assess Rising Mideast Tensions", "AAPL")
    assert not headline_matches_symbol("Alibaba Group Holding Limited (9988.HK) stock price, news, quote and history", "9988.HK")
    assert not headline_matches_symbol("Renegade Gold Inc. Market Cap – SWB:0700", "0700.HK")
    assert not headline_matches_symbol("Baba Miller (foot) questionable vs. 76ers", "9988.HK")
    assert not headline_matches_symbol("Is Tencent Music Entertainment Group (NYSE:TME) Fully Priced on Cash Flow?", "0700.HK")
    assert not headline_matches_symbol("AAPL - Moomoo", "AAPL")
    assert not headline_matches_symbol(
        "Zacks Industry Outlook Highlights Tencent, Versant, Reservoir and Alliance",
        "0700.HK",
        related_tickers=["AENT", "TME", "0700.HK"],
    )
    assert not headline_matches_symbol("Hong Kong Stocks Outperform as Buyers Target Beaten-Down Shares", "0700.HK")
    assert not headline_matches_symbol("Alibaba Health Information Technology Ltd. (ALBHF) Financials", "9988.HK")
    assert headline_matches_symbol("Toyota Car Sales Fall For Tenth Month as China Slump Worsens", "7203.T", aliases=["Toyota"])
    assert not headline_matches_symbol("Nissan shares surge most in 2 years on reports of Toyota tie-up talks", "7203.T", aliases=["Toyota"])
    assert not headline_matches_symbol("Not Apple. Not Nvidia. This Could Be 2027's Biggest Stock Winner", "AAPL", aliases=["Apple"])
    assert not headline_matches_symbol("Taiwan Semiconductor (TSMC) Makes Chips for Nvidia, AMD, Apple, and Broadcom.", "AAPL", aliases=["Apple"])
    assert not headline_matches_symbol("SCHD Doesn't Own Apple or Nvidia. Fidelity's High Dividend ETF Owns Both", "AAPL", aliases=["Apple"])
    assert not headline_matches_symbol("Toyota Boshoku Corp. ADR (TDBOY) Financials - The Wall Street Journal", "7203.T", aliases=["Toyota"])


def test_hk_codes_normalize_and_missing_options_stay_blank():
    assert normalize_symbol("700") == "0700.HK"
    assert normalize_symbol("9988") == "9988.HK"
    missing = chain_from_payload("0700.HK", None, 500.0)
    assert missing.available is False
    assert missing.calls == []
    assert missing.puts == []
    assert "unavailable" in (missing.reason or "").lower()
    live = chain_from_payload(
        "AAPL",
        {
            "expiry": "2027-01-15",
            "expiries": ["2027-01-15"],
            "calls": [{"contractSymbol": "AAPL270115C00200000", "strike": 200, "lastPrice": 12.5, "bid": 12.4, "ask": 12.6, "impliedVolatility": 0.25, "openInterest": 10, "volume": 3}],
            "puts": [{"strike": 200, "lastPrice": 1.1, "impliedVolatility": 1e-5}],
        },
        198.0,
    )
    assert live.available is True
    assert live.calls[0].strike == 200
    assert live.calls[0].impliedVolatility == 25.0
    assert live.puts[0].impliedVolatility is None
    blank = empty_chain("9988.HK", "Options quotes are unavailable for 9988.HK.")
    assert blank.available is False
    assert blank.calls == []
