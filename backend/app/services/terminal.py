"""Cache-aware facade. Reads return immediately; live work happens behind them."""

from __future__ import annotations

import asyncio
import logging
from contextlib import suppress
from datetime import datetime, timezone

from app.adapters.router import MarketRouter
from app.adapters.yfinance_adapter import download_quote_page_market_cap, silence_yfinance, yahoo_fast_market_cap
from app.book import get_book
from app.dashboard import build_dashboard, market_symbols
from app.cache import TTLCache
from app.config import Settings, get_settings
from app.schemas import (
    BootstrapResponse,
    Brief,
    CompanyProfile,
    History,
    HistorySection,
    Meta,
    IndexMonitorSection,
    NewsItem,
    NewsSection,
    OptionChainSection,
    ProfileSection,
    Quote,
    QuoteSection,
    SearchHit,
    ResearchSection,
    Statements,
    StatementsSection,
    SymbolBundle,
)
from app.services.brief import build_brief
from app.services.asia_calendar import fetch_asia_calendar
from app.services.central_banks import empty_central_banks, fetch_central_banks
from app.services.commodities import empty_commodities, fetch_commodities
from app.services.cot import empty_cot, fetch_cot
from app.services.macro import build_eco, build_wei, fetch_fred
from app.services.research import download_research, empty_research
from app.services.indices import build_index_monitor, empty_index_monitor, index_symbols
from app.services.news import fetch_news, headline_matches_symbol
from app.services.options_chain import chain_from_payload, empty_chain
from app.services.company import peer_rows, upcoming_events
from app.services.describe import company_description
from app.services.normalize import option_from_dict, profile_from_parts, statements_from_blocks
from app.services.yahoo_public import attach_market_cap, cap_cache_value, resolve_market_cap
from app.symbols import WEI_SYMBOLS, bloomberg_label, equity_universe, normalize_symbol, search_catalog
from app.util import iso

log = logging.getLogger(__name__)


class Terminal:
    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        self.cache = TTLCache()
        self.book = get_book()
        self.router = MarketRouter(self.settings)
        self.hot: set[str] = set(self.book.symbols_for_desk())
        self.hot.update(market_symbols())
        self.hot.update(index_symbols())
        self._attempted: set[str] = set()
        self._macro_done = False
        self.focus = "AAPL"
        self._tasks: dict[str, asyncio.Task] = {}
        self._quote_lock = asyncio.Lock()
        self._stop = asyncio.Event()
        silence_yfinance()

    def _meta(self, source: str, provider: str, as_of: str, stale: bool = False, warning: str | None = None) -> Meta:
        return Meta(source=source, provider=provider, asOf=as_of, stale=stale, warning=warning)  # type: ignore[arg-type]

    def _section(self, key: str, factory):
        hit = self.cache.get(key, allow_stale=True)
        if not hit:
            return factory()
        section = hit.value
        if hit.fresh:
            return section
        stale = section.model_copy(deep=True)
        stale.meta.source = "cache"
        stale.meta.stale = True
        return stale

    def _kick(self, key: str, factory) -> None:
        if self.settings.disable_live:
            return
        try:
            asyncio.get_running_loop()
        except RuntimeError:
            log.warning("skipped background %s; no running event loop", key)
            return
        current = self._tasks.get(key)
        if current and not current.done():
            return
        task = asyncio.create_task(factory())
        self._tasks[key] = task

        def _done(finished: asyncio.Task) -> None:
            self._tasks.pop(key, None)
            with suppress(asyncio.CancelledError):
                exc = finished.exception()
                if exc:
                    log.warning("background %s failed: %s", key, exc)

        task.add_done_callback(_done)

    def best_quote(self, symbol: str) -> Quote:
        hit = self.cache.get(f"q:{symbol}", allow_stale=True)
        if hit:
            return self._with_cached_cap(hit.value)
        fixture = self.book.quote(symbol)
        if fixture:
            return self._with_cached_cap(fixture)
        return _missing(symbol)

    def _cached_cap_record(self, symbol: str) -> dict | None:
        hit = self.cache.get(f"mcap:{symbol}", allow_stale=True)
        value = hit.value if hit else None
        if isinstance(value, dict):
            return value
        if isinstance(value, (int, float)) and value > 0:
            return {"source": "page", "cap": float(value)}
        return None

    def _with_cached_cap(self, quote: Quote) -> Quote:
        """A quote-page cap replaces a fixture or info cap. An info cap only fills a blank."""
        record = self._cached_cap_record(quote.symbol)
        if not record:
            return quote
        cap = record.get("cap")
        if not isinstance(cap, (int, float)) or cap <= 0:
            return quote
        if record.get("source") == "page":
            return quote.model_copy(update={"marketCap": float(cap)})
        return attach_market_cap(quote, float(cap))

    def quote_section(self, symbols: list[str]) -> QuoteSection:
        clean = _unique(symbols)
        data = [self.best_quote(symbol) for symbol in clean]
        sources = []
        for symbol in clean:
            hit = self.cache.get(f"q:{symbol}", allow_stale=True)
            if hit and hit.fresh:
                sources.append("live")
            elif hit:
                sources.append("cache")
            else:
                sources.append("fixture")
        if sources and all(item == "live" for item in sources):
            source, stale = "live", False
        elif "live" in sources or "cache" in sources:
            source, stale = "cache", "fixture" in sources or "cache" in sources
        else:
            source, stale = "fixture", False
        as_of = data[0].asOf if data else iso()
        warning = None
        if any(quote.status != "ok" for quote in data):
            warning = "One or more symbols did not return a quote."
        return QuoteSection(data=data, meta=self._meta(source, self.router.active_name, as_of, stale, warning))

    def _live_quote(self, symbol: str) -> Quote | None:
        hit = self.cache.get(f"q:{symbol}", allow_stale=True)
        if not hit:
            return None
        quote = hit.value
        if quote.sample or quote.status != "ok" or quote.price is None:
            return None
        return quote

    async def refresh_quotes(self, symbols: list[str]) -> None:
        if self.settings.disable_live:
            return
        symbols = _unique(symbols)
        if not symbols:
            return
        # Dashboard symbols first so the strip paints before the 478-name equity book finishes.
        priority = set(market_symbols()) | set(index_symbols())
        symbols = [symbol for symbol in symbols if symbol in priority] + [symbol for symbol in symbols if symbol not in priority]
        chunk_size = 40
        async with self._quote_lock:
            for i in range(0, len(symbols), chunk_size):
                chunk = symbols[i : i + chunk_size]
                try:
                    quotes = await self.router.get_quotes(chunk)
                except Exception as exc:
                    log.warning("quote refresh failed: %s", exc)
                    continue
                for quote in quotes:
                    merged = self._merge_quote(quote)
                    self.cache.set(f"q:{merged.symbol}", merged, self.settings.cache_ttl_quotes)
                self._attempted = self._attempted.union(chunk)

    def _merge_quote(self, quote: Quote) -> Quote:
        fixture = self.book.quote(quote.symbol)
        if not fixture:
            return quote
        payload = quote.model_dump()
        fallback = fixture.model_dump()
        for key in ("marketCap", "sparkline", "week52High", "week52Low", "avgVolume30d", "name"):
            if payload.get(key) in (None, [], "") and fallback.get(key) not in (None, [], ""):
                payload[key] = fallback[key]
        if payload.get("volume") and payload.get("avgVolume30d") and not payload.get("volumeRatio"):
            payload["volumeRatio"] = payload["volume"] / payload["avgVolume30d"]
        payload["sample"] = False
        return self._with_cached_cap(Quote(**payload))

    async def refresh_market_caps(self, symbols: list[str]) -> None:
        """Read quote-page caps off the quote path and keep them for hours.

        The free instance must not wait on a page fetch for every name before
        the tape paints. Caps that the page does not publish are remembered as
        absent so the same pages are not fetched again until the cache expires.
        """
        if self.settings.disable_live:
            return
        ttl = float(self.settings.cache_ttl_fundamentals)
        for symbol in _unique(symbols):
            if self._stop.is_set():
                return
            cached = self.cache.get(f"mcap:{symbol}")
            if cached and cached.fresh:
                continue
            try:
                loaded, cap = await asyncio.to_thread(download_quote_page_market_cap, symbol)
            except Exception as exc:
                log.info("market cap %s: %s", symbol, exc)
                continue
            if not loaded:
                continue
            info_cap = None
            if not cap:
                try:
                    info_cap = await asyncio.to_thread(yahoo_fast_market_cap, symbol)
                except Exception as exc:
                    log.info("fast market cap %s: %s", symbol, exc)
            current = self._cached_cap_record(symbol)
            self.cache.set(f"mcap:{symbol}", cap_cache_value(True, cap, info_cap, current), ttl)
            await asyncio.sleep(0.05)

    async def refresh_history(self, symbol: str, range_key: str) -> None:
        if self.settings.disable_live:
            return
        try:
            bars, interval = await self.router.get_history(symbol, range_key)
        except Exception as exc:
            log.warning("history %s %s failed: %s", symbol, range_key, exc)
            return
        if len(bars) < 2:
            return
        history = History(symbol=symbol, range=range_key, interval=interval, bars=bars, sample=False)
        section = HistorySection(data=history, meta=self._meta("live", "yfinance", iso()))
        self.cache.set(f"h:{symbol}:{range_key}", section, self.settings.cache_ttl_history)

    def history_section(self, symbol: str, range_key: str) -> HistorySection:
        def factory():
            history = self.book.history(symbol, range_key)
            warning = None if history.bars else f"No bars are available for {symbol}."
            return HistorySection(data=history, meta=self._meta("fixture", self.book.provider, self.book.as_of, warning=warning))

        return self._section(f"h:{symbol}:{range_key}", factory)

    async def refresh_fundamentals(self, symbol: str) -> None:
        if self.settings.disable_live:
            return
        try:
            payload = await self.router.get_fundamentals(symbol)
        except Exception as exc:
            log.warning("fundamentals %s failed: %s", symbol, exc)
            return
        info = payload.get("info") or {}
        currency = info.get("currency") if isinstance(info.get("currency"), str) else "USD"
        statements = statements_from_blocks(symbol, currency, payload.get("income"), payload.get("balance"), payload.get("cashflow"), sample=False)
        self.cache.set(f"s:{symbol}", StatementsSection(data=statements, meta=self._meta("live", "yfinance", iso())), self.settings.cache_ttl_fundamentals)
        quote = self.best_quote(symbol)
        live_quote = quote if quote.status == "ok" and not quote.sample else None
        options_payload = None
        if classify_equity(symbol):
            options_payload = await self.router.get_options(symbol, (live_quote or quote).price)
        options = option_from_dict(options_payload, sample=False)
        peers = peer_rows(payload.get("peers"))
        if peers:
            peers_status, peers_reason, peers_source = "ok", None, "Yahoo Finance recommendations"
        elif payload.get("peersError"):
            peers_status, peers_reason, peers_source = "unavailable", str(payload.get("peersError")), None
        elif payload.get("peerSymbols"):
            peers_status, peers_reason, peers_source = "unavailable", "Yahoo listed peers but none returned a live price.", None
        else:
            peers_status, peers_reason, peers_source = "unavailable", "Yahoo did not list peers for this symbol.", None
        event_payload = payload.get("events") or {}
        events = upcoming_events(event_payload.get("calendar"), event_payload.get("earnings"), datetime.now(timezone.utc).date())
        description_name = info.get("longName") or info.get("shortName") or symbol
        public_summary, public_source = company_description(str(description_name)) if isinstance(description_name, str) else (None, None)
        if events:
            events_status, events_reason = "ok", None
        else:
            events_status, events_reason = "unavailable", "No upcoming date in the Yahoo calendar."
        profile = profile_from_parts(
            symbol,
            info,
            price=live_quote.price if live_quote else None,
            quote=live_quote,
            peers=peers,
            statements=statements,
            options=options,
            sample=False,
            fx=payload.get("fx") if isinstance(payload.get("fx"), dict) else None,
            events=events,
            events_status=events_status,
            events_reason=events_reason,
            peers_status=peers_status,
            peers_reason=peers_reason,
            peers_source=peers_source,
            public_summary=public_summary,
            public_source=public_source,
        )
        page_cap = info.get("pageMarketCap") if isinstance(info.get("pageMarketCap"), (int, float)) else None
        page_loaded = "pageMarketCap" in info
        chosen = resolve_market_cap(page_cap, None if page_cap else profile.marketCap)
        if page_cap and chosen != profile.marketCap:
            profile = profile.model_copy(update={"marketCap": chosen})
        current = self._cached_cap_record(symbol)
        updated = cap_cache_value(page_loaded, page_cap, None if page_cap else profile.marketCap, current)
        if updated is not None:
            self.cache.set(f"mcap:{symbol}", updated, self.settings.cache_ttl_fundamentals)
        self.cache.set(f"q:{symbol}", self._with_cached_cap(quote), self.settings.cache_ttl_quotes)
        self.cache.set(f"p:{symbol}", ProfileSection(data=profile, meta=self._meta("live", "yfinance", iso())), self.settings.cache_ttl_fundamentals)

    def profile_section(self, symbol: str) -> ProfileSection:
        def factory():
            profile = self.book.profile(symbol)
            if self.settings.disable_live:
                profile = profile.model_copy(update={
                    "peers": [],
                    "peersStatus": "unavailable",
                    "peersReason": "Live peer feed is off.",
                    "peersSource": None,
                    "events": [],
                    "eventsStatus": "unavailable",
                    "eventsReason": "Live calendar is off.",
                    "turnoverLocal": None,
                    "turnoverUsd": None,
                    "turnoverStatus": "unavailable",
                    "turnoverReason": "Live turnover is off.",
                    "fxPair": None,
                    "fxRate": None,
                })
            return ProfileSection(data=profile, meta=self._meta("fixture", self.book.provider, self.book.as_of))

        return self._section(f"p:{symbol}", factory)

    def statements_section(self, symbol: str) -> StatementsSection:
        def factory():
            statements = self.book.statements(symbol)
            return StatementsSection(data=statements, meta=self._meta("fixture", self.book.provider, self.book.as_of))

        return self._section(f"s:{symbol}", factory)

    async def refresh_news(self, symbol: str | None = None) -> None:
        if self.settings.disable_live:
            return
        try:
            items, unavailable = await fetch_news(symbol)
        except Exception as exc:
            log.warning("news refresh failed: %s", exc)
            return
        if symbol:
            warning = None if items else f"No stock-specific headlines found for {symbol}."
            if unavailable and items:
                warning = "Some stock headline feeds did not respond."
            section = NewsSection(data=items, meta=self._meta("live", "rss", iso(), warning=warning))
            self.cache.set(f"news:{symbol}", section, self.settings.cache_ttl_news)
            return
        if len(items) < 4:
            return
        warning = None
        if unavailable:
            warning = "Unavailable: " + ", ".join(unavailable)
        section = NewsSection(data=items, meta=self._meta("live", "rss", iso(), warning=warning))
        self.cache.set("news", section, self.settings.cache_ttl_news)

    def news_section(self, symbol: str | None = None) -> NewsSection:
        key = f"news:{symbol}" if symbol else "news"

        def factory():
            if symbol:
                items = _filter_news(self.book.news(), symbol)
                warning = None if items else f"No stock-specific headlines found for {symbol}."
                return NewsSection(data=items, meta=self._meta("fixture", self.book.provider, self.book.as_of, warning=warning))
            return NewsSection(data=self.book.news(), meta=self._meta("fixture", self.book.provider, self.book.as_of))

        global_section = self._section("news", lambda: NewsSection(data=self.book.news(), meta=self._meta("fixture", self.book.provider, self.book.as_of)))
        if not symbol:
            return global_section
        hit = self.cache.get(key, allow_stale=True)
        if hit:
            return self._section(key, factory)
        filtered = _filter_news(global_section.data, symbol)
        if filtered:
            return NewsSection(data=filtered, meta=global_section.meta)
        return NewsSection(
            data=[],
            meta=global_section.meta.model_copy(update={"warning": f"No stock-specific headlines found for {symbol}."}),
        )

    def indices_section(self) -> IndexMonitorSection:
        from app.schemas import IndexMonitorSection as Section

        quotes: dict[str, Quote] = {}
        for symbol in index_symbols():
            quote = self._live_quote(symbol)
            if quote is not None:
                quotes[symbol] = quote
        live = not self.settings.disable_live
        board = (
            empty_index_monitor("Live feed off.")
            if not live
            else build_index_monitor(quotes, attempted=set(self._attempted), live=True)
        )
        quoted = sum(1 for row in board.rows if row.status == "ok")
        source = "live" if quoted else ("fixture" if not live else "cache")
        warning = None
        pending = sum(1 for row in board.rows if row.status == "pending")
        missing = [row.symbol for row in board.rows if row.status == "unavailable"]
        if pending:
            warning = f"Loading cash index quotes ({quoted}/{len(board.rows)})."
        elif missing:
            warning = "No live cash quote: " + ", ".join(missing)
        stale = source != "live"
        return Section(data=board, meta=self._meta(source, "yfinance", iso(), stale=stale, warning=warning))

    async def options_section(self, symbol: str, expiry: str | None = None) -> OptionChainSection:
        key = normalize_symbol(symbol) or symbol
        if self.settings.disable_live:
            return OptionChainSection(
                data=empty_chain(key, "Live feed off."),
                meta=self._meta("fixture", "yfinance", iso(), warning="Live feed off."),
            )
        cache_key = f"optchain:{key}:{expiry or ''}"
        hit = self.cache.get(cache_key, allow_stale=True)
        if hit and hit.fresh:
            return hit.value
        quote = self.best_quote(key)
        spot = quote.price if quote.status == "ok" and not quote.sample else None
        if spot is None:
            self._kick(f"q:{key}", lambda: self.refresh_quotes([key]))
        try:
            payload = await self.router.get_option_chain(key, expiry)
        except Exception as exc:
            log.warning("option chain %s failed: %s", key, exc)
            payload = None
        board = chain_from_payload(key, payload, spot)
        warning = None if board.available else board.reason
        section = OptionChainSection(data=board, meta=self._meta("live", "yfinance", iso(), warning=warning))
        if board.available:
            self.cache.set(cache_key, section, self.settings.cache_ttl_quotes)
        elif hit:
            stale = hit.value.model_copy(deep=True)
            stale.meta.source = "cache"
            stale.meta.stale = True
            return stale
        return section

    async def refresh_macro(self) -> None:
        if self.settings.disable_live:
            return
        series = None
        try:
            series = await fetch_fred(self.settings.fred_api_key)
        except Exception as exc:
            log.warning("macro refresh failed: %s", exc)
        self._macro_done = True
        if series and len(series) >= 3:
            self.cache.set("fred", series, self.settings.cache_ttl_macro)
            self.cache.set("fred-meta", self._meta("live", "fred" if not self.settings.fred_api_key else "fred-api", iso()), self.settings.cache_ttl_macro)
        try:
            asia = await fetch_asia_calendar()
        except Exception as exc:
            log.warning("asia calendar failed: %s", exc)
            asia = {"events": [], "note": "Asia-Pacific calendar did not respond. No Asia rows are shown."}
        self.cache.set("asia-cal", asia, self.settings.cache_ttl_macro)

    def _fred(self) -> tuple[dict, Meta]:
        hit = self.cache.get("fred", allow_stale=True)
        meta_hit = self.cache.get("fred-meta", allow_stale=True)
        if hit:
            meta = meta_hit.value if meta_hit else self._meta("cache", "fred", iso(), stale=not hit.fresh)
            if not hit.fresh:
                meta = meta.model_copy(update={"source": "cache", "stale": True})
            return hit.value, meta
        return self.book.macro(), self._meta("fixture", self.book.provider, self.book.as_of)

    def wei_section(self):
        from app.schemas import WeiSection

        fred, meta = self._fred()
        quotes = {}
        for symbol, _name, _group in WEI_SYMBOLS:
            quotes[symbol] = self.best_quote(symbol)
        board = build_wei(quotes, fred, sample_macro=meta.source != "live")
        if any(not quote.sample for quote in quotes.values()) and meta.source == "fixture":
            meta = meta.model_copy(update={"source": "cache", "stale": True})
        return WeiSection(data=board, meta=meta)

    def eco_section(self):
        from app.schemas import EcoSection

        fred, meta = self._fred()
        asia_hit = self.cache.get("asia-cal", allow_stale=True)
        payload = asia_hit.value if asia_hit and not self.settings.disable_live else None
        events = (payload or {}).get("events") or None
        note = (payload or {}).get("note")
        return EcoSection(
            data=build_eco(fred, sample_macro=meta.source != "live", asia_events=events, asia_note=note),
            meta=meta,
        )

    async def _market_section(self, key: str, ttl: int, provider: str, fetch, empty, section_cls):
        if self.settings.disable_live:
            return section_cls(
                data=empty("Live feed off."),
                meta=self._meta("fixture", provider, iso(), warning="Live feed off."),
            )
        hit = self.cache.get(key, allow_stale=True)
        if hit and hit.fresh:
            return hit.value
        try:
            board = await fetch()
        except Exception as exc:
            log.warning("%s refresh failed: %s", key, exc)
            if hit:
                stale = hit.value.model_copy(deep=True)
                stale.meta.source = "cache"
                stale.meta.stale = True
                return stale
            return section_cls(
                data=empty("The feed did not respond."),
                meta=self._meta("cache", provider, iso(), stale=True, warning="The feed did not respond."),
            )
        section = section_cls(data=board, meta=self._meta("live", provider, iso()))
        self.cache.set(key, section, ttl)
        return section

    async def commodities_section(self):
        from app.schemas import CommoditySection

        return await self._market_section("cmd", 60, "yahoo", fetch_commodities, empty_commodities, CommoditySection)

    async def central_banks_section(self):
        from app.schemas import CentralBankSection

        return await self._market_section(
            "cb",
            self.settings.cache_ttl_macro,
            "official",
            fetch_central_banks,
            empty_central_banks,
            CentralBankSection,
        )

    async def cot_section(self):
        from app.schemas import CotSection

        return await self._market_section("cot", self.settings.cache_ttl_macro, "cftc", fetch_cot, empty_cot, CotSection)

    async def research_section(self, symbol: str) -> ResearchSection:
        key = normalize_symbol(symbol)
        if not key:
            board = empty_research("")
            return ResearchSection(data=board, meta=self._meta("fixture", "yfinance", iso(), warning="Symbol is required."))
        if self.settings.disable_live:
            return ResearchSection(
                data=empty_research(key),
                meta=self._meta("fixture", "yfinance", iso(), warning="Live feed off."),
            )
        cache_key = f"r:{key}"
        hit = self.cache.get(cache_key, allow_stale=True)
        if hit and hit.fresh:
            return hit.value
        try:
            board = await asyncio.to_thread(download_research, key)
        except Exception as exc:
            log.warning("research %s failed: %s", key, exc)
            if hit:
                stale = hit.value.model_copy(deep=True)
                stale.meta.source = "cache"
                stale.meta.stale = True
                return stale
            return ResearchSection(
                data=empty_research(key),
                meta=self._meta("cache", "yfinance", iso(), stale=True, warning="Yahoo research feed did not respond."),
            )
        section = ResearchSection(data=board, meta=self._meta("live", "yfinance", iso()))
        self.cache.set(cache_key, section, self.settings.cache_ttl_fundamentals)
        return section

    def dashboard_section(self):
        quotes: dict[str, Quote] = {}
        symbols = list(dict.fromkeys([*market_symbols(), *index_symbols(), *equity_universe()]))
        for symbol in symbols:
            quote = self._live_quote(symbol)
            if quote is not None:
                quotes[symbol] = quote
        fred_hit = self.cache.get("fred", allow_stale=True)
        # Quote TTL is 20s, shorter than one pass over the 478-name equity book, so a
        # fresh live print is still the last close after the TTL flips. The
        # pill stays LIVE for those prints instead of flashing STALE.
        return build_dashboard(
            quotes,
            fred=fred_hit.value if fred_hit else None,
            attempted=set(self._attempted),
            macro_done=self._macro_done,
            live=not self.settings.disable_live,
            stale=False,
        )

    async def refresh_symbol(self, symbol: str, range_key: str) -> None:
        await asyncio.gather(
            self.refresh_fundamentals(symbol),
            self.refresh_history(symbol, range_key),
            self.refresh_news(symbol),
            return_exceptions=True,
        )

    def bundle(self, symbol: str, range_key: str, *, force: bool = False) -> SymbolBundle:
        symbol = normalize_symbol(symbol) or "AAPL"
        self.focus = symbol
        self.hot.add(symbol)
        if force:
            self._kick(f"force:{symbol}:{range_key}", lambda: self.refresh_symbol(symbol, range_key))
        else:
            self._kick(f"sym:{symbol}:{range_key}", lambda: self.refresh_symbol(symbol, range_key))
        return SymbolBundle(
            symbol=symbol,
            profile=self.profile_section(symbol),
            statements=self.statements_section(symbol),
            history=self.history_section(symbol, range_key),
            news=self.news_section(symbol),
        )

    def bootstrap(self, symbol: str, range_key: str = "1Y") -> BootstrapResponse:
        symbol = normalize_symbol(symbol) or "AAPL"
        self.hot.update(self.book.symbols_for_desk())
        self.hot.add(symbol)
        self._kick("quotes", lambda: self.refresh_quotes(list(self.hot)))
        self._kick("caps", lambda: self.refresh_market_caps(list(self.hot)))
        self._kick("news", self.refresh_news)
        self._kick("macro", self.refresh_macro)
        return BootstrapResponse(
            quotes=self.quote_section(list(dict.fromkeys([*self.book.symbols_for_desk(), symbol]))),
            news=self.news_section(None),
            wei=self.wei_section(),
            eco=self.eco_section(),
            bundle=self.bundle(symbol, range_key),
            serverTime=iso(),
            providers=self.provider_status(),
        )

    async def force_refresh(self, symbols: list[str], scope: str, range_key: str) -> dict:
        symbols = _unique(symbols or list(self.hot))
        self.hot.update(symbols)
        tasks = []
        if scope in {"all", "quotes"}:
            tasks.append(self.refresh_quotes(list(self.hot)))
        if scope in {"all", "news"}:
            tasks.append(self.refresh_news(self.focus))
        if scope in {"all", "macro"}:
            tasks.append(self.refresh_macro())
        if scope in {"all", "fundamentals"}:
            tasks.append(self.refresh_symbol(self.focus, range_key))
        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)
        return {"ok": True, "refreshed": scope, "asOf": iso()}

    def brief(self, symbols: list[str]) -> Brief:
        symbols = _unique(symbols or list(self.book.symbols_for_desk())[:10])
        quotes = [self.best_quote(symbol) for symbol in symbols]
        news = self.news_section(None)
        wei = self.wei_section()
        eco = self.eco_section()
        sample = all(quote.sample for quote in quotes) or all(item.sample for item in news.data[:5])
        return build_brief(quotes, news.data, wei.data, eco.data, sample=sample)

    def search(self, query: str) -> list[SearchHit]:
        return [
            SearchHit(
                symbol=row["symbol"],
                name=row["name"],
                assetClass=row["assetClass"],
                exchange=row["exchange"],
                label=bloomberg_label(row["symbol"]),
            )
            for row in search_catalog(query)
        ]

    def provider_status(self) -> dict:
        settings = self.settings
        return {
            "market": self.router.active_name,
            "macro": "fred" if not settings.fred_api_key else "fred-api",
            "news": "rss",
            "live": not settings.disable_live,
            "snapshotAsOf": self.book.as_of if self.book.raw else None,
            "keys": {
                "finnhub": bool(settings.finnhub_api_key),
                "fmp": bool(settings.fmp_api_key),
                "alphavantage": bool(settings.alphavantage_api_key),
                "twelvedata": bool(settings.twelvedata_api_key),
                "fred": bool(settings.fred_api_key),
            },
            "cache": self.cache.stats(),
        }

    async def warm_loop(self) -> None:
        if self.settings.disable_live:
            return
        await asyncio.sleep(0.4)
        macro_task = asyncio.create_task(self.refresh_macro())
        await self.refresh_quotes(list(self.hot))
        self._kick("caps", lambda: self.refresh_market_caps(list(self.hot)))
        with suppress(Exception):
            await macro_task
        await self.refresh_news()
        await self.refresh_symbol("AAPL", "1Y")
        tick = 0
        while not self._stop.is_set():
            try:
                await asyncio.wait_for(self._stop.wait(), 25)
                return
            except asyncio.TimeoutError:
                pass
            tick += 1
            await self.refresh_quotes(list(self.hot))
            if tick % 12 == 0:
                self._kick("caps", lambda: self.refresh_market_caps(list(self.hot)))
            if tick % 6 == 0:
                await self.refresh_news()
            if tick % 40 == 0:
                await self.refresh_macro()


def _unique(symbols: list[str]) -> list[str]:
    out: list[str] = []
    for raw in symbols:
        symbol = normalize_symbol(raw)
        if symbol and symbol not in out and len(symbol) <= 24:
            out.append(symbol)
    return out


def _missing(symbol: str) -> Quote:
    from app.symbols import classify, currency_for, exchange_for, name_for

    return Quote(
        symbol=symbol,
        name=name_for(symbol),
        label=bloomberg_label(symbol),
        assetClass=classify(symbol),
        currency=currency_for(symbol),
        exchange=exchange_for(symbol),
        status="unavailable",
        sample=True,
        asOf=iso(),
    )


def _filter_news(items: list[NewsItem], symbol: str) -> list[NewsItem]:
    return [item for item in items if headline_matches_symbol(item.headline, symbol)]


def classify_equity(symbol: str) -> bool:
    from app.symbols import classify

    return classify(symbol) == "equity"


_TERMINAL: Terminal | None = None


def get_terminal() -> Terminal:
    global _TERMINAL
    if _TERMINAL is None:
        _TERMINAL = Terminal()
    return _TERMINAL
