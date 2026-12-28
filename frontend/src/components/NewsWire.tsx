import { useEffect, useMemo, useState } from "react";
import { useTerminal } from "../context/TerminalContext.tsx";
import { api } from "../lib/api.ts";
import { relativeTime, stamp } from "../lib/format.ts";
import type { NewsAsset, NewsItem, NewsSource } from "../types.ts";
import { EmptyNote, PanelFrame, SourcePill } from "./bits.tsx";
import { Modal } from "./ui/dialog.tsx";
import { Input } from "./ui/input.tsx";

const SOURCES: NewsSource[] = ["ALL", "REUTERS", "BLOOMBERG", "WSJ", "YAHOO", "NIKKEI", "SCMP", "RTHK", "HKMA", "FT"];
const ASSETS: NewsAsset[] = ["ALL", "Equities", "Macro/Rates", "Asia/EM", "Tech", "Energy"];

const SOURCE_TAB: Record<NewsSource, string> = {
  ALL: "ALL",
  REUTERS: "REU",
  BLOOMBERG: "BLO",
  WSJ: "WSJ",
  YAHOO: "YAH",
  NIKKEI: "NIK",
  SCMP: "SCMP",
  RTHK: "RTHK",
  HKMA: "HKMA",
  FT: "FT",
};

function Badge({ source }: { source: string }) {
  return <span className="border border-amber/40 px-1.5 py-0.5 text-[11px] leading-none tracking-wide text-amber">{source}</span>;
}

function Sentiment({ item }: { item: NewsItem }) {
  const color = item.sentiment === "BULLISH" ? "text-up" : item.sentiment === "BEARISH" ? "text-down" : "text-muted";
  return (
    <span className={`text-[11px] leading-none ${color}`}>
      {item.sentiment} {item.impact}
    </span>
  );
}

function newsTime(iso: string): string {
  if (!iso) return "time unavailable";
  return relativeTime(iso);
}

export function NewsWire({ mode }: { mode: "rail" | "full" }) {
  const { news, symbolNews, newsMeta, symbolNewsMeta, setActiveNews, selectTicker, watchlist, symbol } = useTerminal();
  const [tickerNews, setTickerNews] = useState<NewsItem[] | null>(null);
  const [tickerMeta, setTickerMeta] = useState<typeof newsMeta>(null);
  const sourceItems = mode === "full" ? (tickerNews ?? symbolNews) : news;
  const meta = mode === "full" ? tickerMeta ?? symbolNewsMeta : newsMeta;
  const [source, setSource] = useState<NewsSource>("ALL");
  const [asset, setAsset] = useState<NewsAsset>("ALL");
  const [query, setQuery] = useState("");
  const [onlyBook, setOnlyBook] = useState(false);

  useEffect(() => {
    if (mode !== "full") return;
    let cancel = false;
    const load = () => {
      api.news(symbol).then((section) => {
        if (cancel) return;
        setTickerNews(section.data);
        setTickerMeta(section.meta);
      }).catch(() => undefined);
    };
    setTickerNews(null);
    load();
    const timer = window.setInterval(load, 20000);
    return () => {
      cancel = true;
      window.clearInterval(timer);
    };
  }, [mode, symbol]);

  const rows = useMemo(() => {
    return sourceItems.filter((item) => {
      if (source !== "ALL" && item.source !== source) return false;
      if (asset !== "ALL" && item.assetClass !== asset) return false;
      if (onlyBook && !item.tickers.some((ticker) => watchlist.includes(ticker))) return false;
      if (query && !`${item.headline} ${item.summary}`.toLowerCase().includes(query.toLowerCase())) return false;
      return true;
    });
  }, [sourceItems, source, asset, onlyBook, query, watchlist]);

  const toolbar = (
    <div className="space-y-1.5 px-2 py-2">
      <div className="flex flex-wrap gap-1">
        {SOURCES.map((item) => (
          <button key={item} type="button" onClick={() => setSource(item)} className={`px-1.5 py-1 text-[11px] leading-none ${source === item ? "bg-amber text-background" : "text-muted"}`}>
            {SOURCE_TAB[item]}
          </button>
        ))}
        <button type="button" onClick={() => setOnlyBook((value) => !value)} className={`ml-auto px-1.5 py-1 text-[11px] leading-none ${onlyBook ? "text-amber" : "text-dim"}`}>
          BOOK
        </button>
      </div>
      {mode === "full" ? (
        <div className="flex flex-wrap items-center gap-1">
          {ASSETS.map((item) => (
            <button key={item} type="button" onClick={() => setAsset(item)} className={`px-1.5 py-1 text-[11px] leading-none ${asset === item ? "text-amber" : "text-dim"}`}>
              {item}
            </button>
          ))}
          <Input value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Filter headlines" className="ml-auto h-7 max-w-40 text-[12px]" aria-label="Filter headlines" />
        </div>
      ) : null}
      {meta?.warning ? <div className="text-[11px] text-amber">{meta.warning}</div> : null}
    </div>
  );

  return (
    <PanelFrame
      code={mode === "full" ? "N" : undefined}
      title={mode === "full" ? `${symbol} news wire` : "News wire"}
      right={<SourcePill meta={meta} />}
      toolbar={toolbar}
    >
      {rows.length === 0 ? (
        <EmptyNote>
          {mode === "full"
            ? (meta?.warning || `No stock-specific headlines found for ${symbol}.`)
            : "No headlines match this filter. Clear it or press R to refresh the wire."}
        </EmptyNote>
      ) : null}
      {rows.map((item) => (
        <article key={item.id} className={`border-b border-border px-2 py-2.5 ${item.breaking ? "breaking-row" : ""}`}>
          <button type="button" onClick={() => setActiveNews(item)} className="w-full text-left">
            <div className="flex min-h-5 flex-wrap items-center gap-2">
              <Badge source={item.source} />
              <span className="text-[12px] leading-none text-dim" title={item.publishedAt ? stamp(item.publishedAt) : "This feed did not publish a time"}>
                {newsTime(item.publishedAt)}
              </span>
              {item.breaking ? <span className="text-[11px] leading-none text-down">BREAK</span> : null}
              {item.sample ? <span className="text-[11px] leading-none text-amber">SMP</span> : null}
              <Sentiment item={item} />
            </div>
            <h3 className="mt-1.5 text-[14px] leading-snug text-foreground">{item.headline}</h3>
          </button>
          <div className="mt-1.5 flex flex-wrap items-center gap-2">
            {item.url ? (
              <a className="text-[12px] text-amber hover:underline" href={item.url} target="_blank" rel="noreferrer">
                Open link
              </a>
            ) : null}
            {item.keywords.map((keyword) => (
              <span key={keyword} className="bg-amber/15 px-1 text-[10px] uppercase text-amber">
                {keyword}
              </span>
            ))}
            {item.tickers.map((ticker) => (
              <button key={ticker} type="button" onClick={() => selectTicker(ticker)} className="text-[12px] text-amber hover:underline">
                {ticker}
              </button>
            ))}
          </div>
        </article>
      ))}
    </PanelFrame>
  );
}

export function NewsDrawer() {
  const { activeNews, setActiveNews, selectTicker } = useTerminal();
  const item = activeNews;
  return (
    <Modal open={item != null} onOpenChange={(open) => !open && setActiveNews(null)} title="READER" side>
      {item ? (
        <div className="space-y-3 p-3">
          <div className="flex flex-wrap items-center gap-2 text-[12px]">
            <Badge source={item.source} />
            <span className="text-dim">{item.publishedAt ? stamp(item.publishedAt) : "time unavailable"}</span>
            <Sentiment item={item} />
          </div>
          <h2 className="text-[16px] leading-snug text-foreground">{item.headline}</h2>
          {item.summary && item.summary !== item.headline ? (
            <p className="copy text-[14px] leading-relaxed text-muted">{item.summary}</p>
          ) : null}
          <div>
            <div className="text-[10px] uppercase tracking-wide text-dim">Extracted tickers</div>
            <div className="mt-1 flex flex-wrap gap-2">
              {item.tickers.length === 0 ? <span className="text-[12px] text-muted">None detected in the snippet.</span> : null}
              {item.tickers.map((ticker) => (
                <button key={ticker} type="button" className="border border-border px-2 py-1 text-[11px] text-amber" onClick={() => selectTicker(ticker)}>
                  {ticker}
                </button>
              ))}
            </div>
          </div>
          <p className="text-[10px] leading-relaxed text-dim">
            Sentiment is a lexicon score on the headline and RSS snippet, not a model forecast. The body stays at the publisher.
          </p>
          {item.url ? (
            <a className="inline-block border border-amber px-3 py-2 text-[11px] text-amber" href={item.url} target="_blank" rel="noreferrer">
              Open original
            </a>
          ) : null}
        </div>
      ) : null}
    </Modal>
  );
}
