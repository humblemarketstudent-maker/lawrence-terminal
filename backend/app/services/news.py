"""Public RSS aggregation. Headlines and outbound links only — no article scraping."""

from __future__ import annotations

import asyncio
import logging
import re
from datetime import datetime, timezone
from urllib.parse import urlparse

import feedparser
import httpx

from app.book import _decorate_news
from app.symbols import name_for, normalize_symbol

log = logging.getLogger(__name__)

UA = "APEX Terminal research@apex-terminal.local"

# Existing desk sources stay on the Google News site queries already in use.
GLOBAL_FEEDS: list[tuple[str, str, tuple[str, ...] | None, bool]] = [
    ("REUTERS", "https://news.google.com/rss/search?q=site:reuters.com+when:3d+(markets+OR+stocks+OR+Fed)&hl=en-US&gl=US&ceid=US:en", None, True),
    ("BLOOMBERG", "https://news.google.com/rss/search?q=site:bloomberg.com+when:3d+(markets+OR+stocks)&hl=en-US&gl=US&ceid=US:en", None, True),
    ("WSJ", "https://news.google.com/rss/search?q=site:wsj.com+when:3d+(markets+OR+stocks+OR+Fed)&hl=en-US&gl=US&ceid=US:en", None, True),
    ("YAHOO", "https://news.google.com/rss/search?q=site:finance.yahoo.com+when:3d+(stocks+OR+markets)&hl=en-US&gl=US&ceid=US:en", None, True),
    # Asia-related publisher feeds. Hosts are checked so a syndicated item is not relabeled.
    ("NIKKEI", "https://asia.nikkei.com/rss/feed/nar", ("asia.nikkei.com", "nikkei.com"), False),
    ("SCMP", "https://www.scmp.com/rss/92/feed", ("scmp.com",), False),
    ("RTHK", "https://rthk9.rthk.hk/rthk/news/rss/e_expressnews_efinance.xml", ("rthk.hk",), False),
    ("HKMA", "https://www.hkma.gov.hk/eng/other-information/rss/rss_press-release.xml", ("hkma.gov.hk",), False),
    ("FT", "https://www.ft.com/asia-pacific?format=rss", ("ft.com",), False),
]

# Dual listings used only as a headline source when the selected symbol is thin.
RELATED_LISTINGS: dict[str, tuple[str, ...]] = {
    "9988.HK": ("BABA",),
    "BABA": ("9988.HK",),
    "0700.HK": ("TCEHY",),
    "TCEHY": ("0700.HK",),
    "3690.HK": ("MPNGY",),
    "MPNGY": ("3690.HK",),
    "1810.HK": ("XIACY",),
    "XIACY": ("1810.HK",),
    "2330.TW": ("TSM",),
    "TSM": ("2330.TW",),
    "ASML.AS": ("ASML",),
    "ASML": ("ASML.AS",),
    "005930.KS": ("SSNLF",),
    "7203.T": ("TM",),
    "TM": ("7203.T",),
    "6758.T": ("SONY",),
    "SONY": ("6758.T",),
}

# Sibling listings that share a word with the selected company.
_OTHER_COMPANY = {
    "0700.HK": ("tencent music", "tme"),
    "TCEHY": ("tencent music", "tme"),
    "9988.HK": ("alibaba health", "alibaba pictures", "alibaba cloud"),
    "BABA": ("alibaba health", "alibaba pictures"),
    "7203.T": ("toyota tsusho", "toyota boshoku", "toyota industries"),
    "TM": ("toyota tsusho", "toyota boshoku", "toyota industries"),
}

STOCK_PUBLISHERS = (
    ("BLOOMBERG", "bloomberg.com"),
    ("REUTERS", "reuters.com"),
    ("WSJ", "wsj.com"),
    ("YAHOO", "finance.yahoo.com"),
)

_NAME_NOISE = re.compile(
    r"\b(inc|corp|corporation|ltd|limited|plc|group|holdings|holding|company|co|sa|ag|nv|se|hk|adr|the)\b\.?",
    re.I,
)
_QUOTE_PAGE = re.compile(
    r"(stock price,\s*news,\s*quote|stock price and data|stock price forecast|should you buy|upcoming deadline|quote and history|company & people|american depositary shares| - moomoo\b|stock price & latest news|stock price today|historical prices|financials - the wall street journal|meta_title_quote|large capitalization stocks|stock analysis)",
    re.I,
)


def _google_url(query: str) -> str:
    return "https://news.google.com/rss/search?" + str(httpx.QueryParams({"q": query, "hl": "en-US", "gl": "US", "ceid": "US:en"}))


def feeds_for_ticker(symbol: str) -> list[tuple[str, str, tuple[str, ...] | None, bool]]:
    """Kept for callers that still want the old pair. Ticker news uses symbol_queries()."""
    key = normalize_symbol(symbol) or symbol
    return [
        ("WIRE", _google_url(f"{key} stock when:7d"), None, False),
        ("YAHOO", f"https://feeds.finance.yahoo.com/rss/2.0/headline?s={key}&region=US&lang=en-US", None, False),
    ]


def _host_matches(url: str, hosts: tuple[str, ...] | None) -> bool:
    if not hosts:
        return True
    host = (urlparse(url).hostname or "").lower()
    if not host:
        return False
    return any(host == allowed or host.endswith("." + allowed) for allowed in hosts)


def _published_at(entry) -> str:
    stamp = getattr(entry, "published_parsed", None) or getattr(entry, "updated_parsed", None)
    if not stamp:
        return ""
    try:
        return datetime(*stamp[:6], tzinfo=timezone.utc).isoformat()
    except (TypeError, ValueError):
        return ""


def _publisher_of(entry) -> str:
    source = getattr(entry, "source", None)
    if source is None:
        return ""
    title = getattr(source, "title", None)
    if title:
        return str(title)
    if isinstance(source, str):
        return source
    return ""


def company_aliases(symbol: str, hinted_name: str | None = None) -> list[str]:
    raw = name_for(symbol, hinted_name)
    cleaned = _NAME_NOISE.sub(" ", raw or "")
    cleaned = re.sub(r"[^A-Za-z0-9&.\- ]+", " ", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    aliases: list[str] = []
    if cleaned and cleaned.upper() != symbol.upper() and len(cleaned) >= 3:
        aliases.append(cleaned)
        first = cleaned.split(" ")[0]
        if len(first) >= 4 and first.lower() not in {item.lower() for item in aliases}:
            aliases.append(first)
    return aliases


def related_listings(symbol: str) -> list[str]:
    return list(RELATED_LISTINGS.get(symbol, ()))


def _tokens_for(symbol: str, aliases: list[str], related: list[str]) -> list[str]:
    tokens = [symbol, *related, *aliases]
    if symbol.endswith(".HK"):
        code = symbol[:-3]
        bare = code.lstrip("0") or "0"
        tokens.extend([f"{code}.HK", f"{bare} HK", f"{code} HK", f"SEHK:{bare}", f"SEHK:{code}"])
    seen: set[str] = set()
    out: list[str] = []
    for token in tokens:
        key = token.strip()
        if not key or key.upper() in seen:
            continue
        seen.add(key.upper())
        out.append(key)
    return out


def headline_matches_symbol(
    headline: str,
    symbol: str,
    aliases: list[str] | None = None,
    related: list[str] | None = None,
    related_tickers: list[str] | None = None,
) -> bool:
    if not headline or _QUOTE_PAGE.search(headline):
        return False
    aliases = aliases if aliases is not None else company_aliases(symbol)
    related = related if related is not None else related_listings(symbol)
    lowered = headline.lower()
    names_this = bool(re.search(r"tencent holdings|0700\.hk|tcehy|700 hk|alibaba group|\bbaba\b|9988\.hk|toyota motor|7203\.t|\btm\b", headline, re.I))
    for other in _OTHER_COMPANY.get(symbol, ()):
        if other in lowered and not names_this:
            return False
    if symbol in {"0700.HK", "TCEHY"} and related_tickers:
        tickers = {item.upper() for item in related_tickers}
        if "TME" in tickers and not re.search(r"tencent holdings|0700\.HK|TCEHY|700 HK", headline, re.I):
            return False
    if symbol in {"0700.HK", "TCEHY"} and re.search(r"tencent music", headline, re.I):
        if not re.search(r"tencent holdings|0700\.HK|TCEHY|700 HK", headline, re.I):
            return False
    if symbol in {"0700.HK", "TCEHY"} and re.search(r"zacks industry outlook highlights tencent", headline, re.I):
        if not re.search(r"tencent holdings|0700\.HK|TCEHY|700 HK", headline, re.I):
            return False
    # Tickers stay case-sensitive so BABA does not match a person named Baba.
    matched = False
    for token in [symbol, *related]:
        if len(token) <= 2:
            continue
        if re.search(rf"(?<![A-Za-z0-9]){re.escape(token)}(?![A-Za-z0-9])", headline):
            matched = True
            break
        if token.endswith(".HK"):
            code = token[:-3]
            bare = code.lstrip("0") or "0"
            for form in (f"{bare} HK", f"{code} HK", f"SEHK:{bare}", f"SEHK:{code}"):
                if re.search(rf"(?<![A-Za-z0-9]){re.escape(form)}(?![A-Za-z0-9])", headline, re.I):
                    matched = True
                    break
        if matched:
            break
    blob = headline.upper()
    if not matched:
        for alias in aliases:
            needle = alias.upper()
            if len(needle) < 3:
                continue
            if re.search(rf"(?<![A-Z0-9]){re.escape(needle)}(?![A-Z0-9])", blob):
                matched = True
                break
    if not matched:
        return False
    first = re.match(r"([A-Z]{2,5})\b", headline)
    if first and first.group(1) not in {symbol, *related} and first.group(1) not in {alias.upper() for alias in aliases}:
        return False
    # Keep headlines whose subject is this company, not a passing mention.
    lead = headline[:36]
    names = [symbol, *related, *aliases]
    if any(re.search(rf"(?<![A-Za-z0-9]){re.escape(name)}(?![A-Za-z0-9])", lead, re.I) for name in names if len(name) >= 3):
        if aliases and re.match(rf"not\s+{re.escape(aliases[0])}\b", headline, re.I):
            return False
        return True
    return False


def _is_quote_or_forum(headline: str, url: str) -> bool:
    blob = f"{headline} {url}".lower()
    if _QUOTE_PAGE.search(headline):
        return True
    if "moomoo.com" in blob or "/quote/" in blob or "finance.yahoo.com/quote" in blob or "moomoo" in blob:
        return True
    if "/markets/stocks/" in blob and "stock price" in blob:
        return True
    return False


def publisher_label(publisher: str, url: str, headline: str) -> str | None:
    blob = f"{publisher} {url} {headline}".lower()
    if "bloomberg" in blob:
        return "BLOOMBERG"
    if "reuters" in blob:
        return "REUTERS"
    if "wsj.com" in blob or "wall street journal" in blob or publisher.strip().upper() == "WSJ" or headline.rstrip().endswith("WSJ"):
        return "WSJ"
    if "finance.yahoo.com" in blob or "yahoo finance" in blob or publisher.strip().lower() in {"yahoo finance", "yahoo"}:
        return "YAHOO"
    return None


async def _read_feed(
    client: httpx.AsyncClient,
    source: str,
    url: str,
    hosts: tuple[str, ...] | None,
    keep_summary: bool,
) -> list[dict]:
    response = await client.get(url)
    response.raise_for_status()
    parsed = feedparser.parse(response.content)
    items = []
    for entry in parsed.entries[:14]:
        title = getattr(entry, "title", "") or ""
        if not title:
            continue
        link = getattr(entry, "link", "") or ""
        if hosts and not _host_matches(link, hosts):
            continue
        blob = f"{title} {link}".lower()
        if "fool.com" in blob or "motley" in blob:
            continue
        if source == "YAHOO" and "yahoo" not in blob and "finance.yahoo.com" not in blob:
            # Yahoo's headline RSS syndicates third parties. Keep only Yahoo-hosted items.
            if "yahoo" not in title.lower():
                continue
        publisher = _publisher_of(entry)
        items.append(
            {
                "headline": title,
                "source": publisher or source,
                "url": link,
                "publishedAt": _published_at(entry),
                "summary": (getattr(entry, "summary", "") or "") if keep_summary else "",
            }
        )
    return items


async def _yahoo_search(client: httpx.AsyncClient, query: str) -> tuple[list[dict], str | None]:
    url = "https://query1.finance.yahoo.com/v1/finance/search?" + str(
        httpx.QueryParams({"q": query, "quotesCount": 3, "newsCount": 12, "listsCount": 0})
    )
    response = await client.get(url)
    response.raise_for_status()
    payload = response.json()
    hinted = None
    for quote in payload.get("quotes") or []:
        hinted = quote.get("longname") or quote.get("shortname") or hinted
        if hinted:
            break
    items = []
    for row in payload.get("news") or []:
        title = str(row.get("title") or "")
        link = str(row.get("link") or "")
        if not title:
            continue
        published = ""
        stamp = row.get("providerPublishTime")
        if isinstance(stamp, (int, float)) and stamp > 0:
            published = datetime.fromtimestamp(stamp, tz=timezone.utc).isoformat()
        tickers = row.get("relatedTickers") or []
        items.append(
            {
                "headline": title,
                "source": str(row.get("publisher") or ""),
                "url": link,
                "publishedAt": published,
                "summary": "",
                "relatedTickers": [str(item) for item in tickers if item],
            }
        )
    return items, hinted


async def _read_ticker_rss(client: httpx.AsyncClient, symbol: str) -> list[dict]:
    url = f"https://feeds.finance.yahoo.com/rss/2.0/headline?s={symbol}&region=US&lang=en-US"
    response = await client.get(url)
    response.raise_for_status()
    parsed = feedparser.parse(response.content)
    items = []
    for entry in parsed.entries[:18]:
        title = getattr(entry, "title", "") or ""
        link = getattr(entry, "link", "") or ""
        if not title:
            continue
        host = (urlparse(link).hostname or "").replace("www.", "")
        items.append(
            {
                "headline": title,
                "source": _publisher_of(entry) or host,
                "url": link,
                "publishedAt": _published_at(entry),
                "summary": "",
            }
        )
    return items


async def _read_publisher_search(client: httpx.AsyncClient, source: str, site: str, query: str) -> list[dict]:
    url = _google_url(f'site:{site} when:14d {query}')
    response = await client.get(url)
    if response.status_code == 429:
        await asyncio.sleep(1.2)
        response = await client.get(url)
    response.raise_for_status()
    parsed = feedparser.parse(response.content)
    items = []
    for entry in parsed.entries[:30]:
        title = getattr(entry, "title", "") or ""
        link = getattr(entry, "link", "") or ""
        if not title:
            continue
        publisher = _publisher_of(entry) or source
        items.append(
            {
                "headline": title,
                "source": publisher,
                "url": link,
                "publishedAt": _published_at(entry),
                "summary": "",
            }
        )
    return items


async def fetch_symbol_news(symbol: str) -> tuple[list, list[str]]:
    key = normalize_symbol(symbol) or symbol
    related = related_listings(key)
    aliases = company_aliases(key)
    raw: list[dict] = []
    unavailable: list[str] = []
    timeout = httpx.Timeout(8.0, connect=4.0)
    async with httpx.AsyncClient(timeout=timeout, follow_redirects=True, headers={"User-Agent": UA}) as client:
        try:
            _items, hinted = await _yahoo_search(client, key)
            if hinted:
                aliases = company_aliases(key, hinted) or aliases
        except Exception as exc:
            log.warning("yahoo name lookup %s failed: %s", key, exc)

        queries = [key, *related, *aliases]
        # Prefer the company name in publisher searches; keep tickers as well.
        search_terms = []
        for term in [*aliases, key, *related]:
            if term and term not in search_terms:
                search_terms.append(term)
        query = " OR ".join(f'"{term}"' if " " in term or "." in term else term for term in search_terms[:4])

        tasks = []
        labels = []
        for source, site in STOCK_PUBLISHERS:
            tasks.append(_read_publisher_search(client, source, site, query))
            labels.append(f"{source}:{query}")
        for listing in [key, *related]:
            tasks.append(_read_ticker_rss(client, listing))
            labels.append(f"rss:{listing}")
            tasks.append(_yahoo_search(client, listing))
            labels.append(f"search:{listing}")
        for alias in aliases[:2]:
            tasks.append(_yahoo_search(client, alias))
            labels.append(f"search:{alias}")

        results = await asyncio.gather(*tasks, return_exceptions=True)

    for label, result in zip(labels, results):
        if isinstance(result, Exception):
            log.warning("ticker news %s failed: %s", label, result)
            unavailable.append(label)
            continue
        rows = result[0] if isinstance(result, tuple) else result
        raw.extend(rows)

    kept = []
    seen: set[str] = set()
    for row in raw:
        headline = str(row.get("headline") or "")
        url = str(row.get("url") or "")
        label = publisher_label(str(row.get("source") or ""), url, headline)
        if not label:
            continue
        if _is_quote_or_forum(headline, url):
            continue
        cleaned = headline.split(" - ")[0].strip()
        if len(cleaned) < 18:
            continue
        if re.search(r"\b(daily etp|options etp|3x short|3x long)\b", cleaned, re.I):
            continue
        if re.fullmatch(r"[A-Za-z0-9 .,&'-]+ (ADR|Inc\.|Corp\.|Ltd\.|Limited)", cleaned):
            continue
        if not headline_matches_symbol(headline, key, aliases, related, row.get("relatedTickers")):
            continue
        stamp = headline.strip().lower()
        if stamp in seen:
            continue
        seen.add(stamp)
        kept.append({**row, "source": label, "summary": ""})
    items = _decorate_news(kept, sample=False)
    matched = [item for item in items if headline_matches_symbol(item.headline, key, aliases, related)]
    return matched, unavailable


async def fetch_news(symbol: str | None = None) -> tuple[list, list[str]]:
    if symbol:
        return await fetch_symbol_news(symbol)
    feeds = list(GLOBAL_FEEDS)
    raw: list[dict] = []
    unavailable: list[str] = []
    timeout = httpx.Timeout(8.0, connect=4.0)
    async with httpx.AsyncClient(timeout=timeout, follow_redirects=True, headers={"User-Agent": UA}) as client:

        async def _one(source: str, url: str, hosts: tuple[str, ...] | None, keep_summary: bool) -> tuple[str, list[dict] | None]:
            try:
                return source, await _read_feed(client, source, url, hosts, keep_summary)
            except Exception as exc:
                log.warning("news feed %s failed: %s", source, exc)
                return source, None

        results = await asyncio.gather(*[_one(source, url, hosts, keep_summary) for source, url, hosts, keep_summary in feeds])
    seen_fail: set[str] = set()
    for source, rows in results:
        if rows is None:
            if source not in seen_fail and source != "WIRE":
                unavailable.append(source)
                seen_fail.add(source)
            continue
        if not rows and source not in {"WIRE", "YAHOO"}:
            if source not in seen_fail:
                unavailable.append(source)
                seen_fail.add(source)
            continue
        raw.extend(rows)
    items = _decorate_news(raw, sample=False)
    return items, unavailable
