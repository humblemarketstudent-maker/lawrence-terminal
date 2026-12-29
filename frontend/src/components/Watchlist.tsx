import { useEffect, useMemo, useRef, useState, type KeyboardEvent } from "react";
import { useTerminal, type WatchSortKey } from "../context/TerminalContext.tsx";
import { api } from "../lib/api.ts";
import { ASIA_WATCHLIST } from "../lib/asiaWatchlist.ts";
import { countsTowardBreadth } from "../lib/breadth.ts";
import { CAP_FX_PAIRS, usdMarketCap } from "../lib/cap.ts";
import { downloadCsv } from "../lib/csv.ts";
import { formatCompact, formatMove, formatPct, formatPrice, toneClass } from "../lib/format.ts";
import { deskLabel } from "../lib/label.ts";
import type { Quote } from "../types.ts";
import { PanelFrame, RangeTrack, Sparkline, useFlash } from "./bits.tsx";
import { Input } from "./ui/input.tsx";

function displayName(quote: Quote | undefined): string {
  if (!quote) return "Loading";
  return quote.name || "—";
}

function Row({
  symbol,
  highlighted,
  compact,
  removable = true,
  blankMissing = false,
}: {
  symbol: string;
  highlighted: boolean;
  compact: boolean;
  removable?: boolean;
  blankMissing?: boolean;
}) {
  const { quotes, symbol: active, selectTicker, removeTicker } = useTerminal();
  const quote = quotes[symbol];
  const flash = useFlash(quote?.price);
  const move = formatMove(quote ?? { change: null, changePct: null, assetClass: "equity" });
  const up = (quote?.change ?? 0) >= 0;
  const tone = toneClass(move.tone);
  const missing = quote?.price == null;
  const price = blankMissing && missing ? "" : quote?.status === "unavailable" ? "NO DATA" : formatPrice(quote?.price, quote?.assetClass);
  const label = quote?.label ?? symbol;
  const marked = active === symbol ? "bg-amber/10" : highlighted ? "bg-white/[0.04]" : "hover:bg-white/[0.03]";
  const bar = highlighted ? "shadow-[inset_2px_0_0_#ff9900]" : "";
  return (
    <div
      id={`watch-row-${symbol}`}
      data-idx={symbol}
      role="option"
      aria-selected={highlighted}
      className={`border-b border-border px-2 ${compact ? "py-1" : "py-1.5"} ${marked} ${bar}`}
    >
      <div className="flex items-center gap-1">
        <button
          type="button"
          onClick={() => selectTicker(symbol)}
          className="grid min-w-0 flex-1 grid-cols-[minmax(0,1fr)_auto_auto] items-center gap-2 text-left"
        >
          <span className="flex min-w-0 items-baseline gap-2">
            <span className="max-w-[54%] shrink-0 truncate text-[12px] text-amber">{label}</span>
            <span className="min-w-0 flex-1 truncate text-[10px] text-dim">{displayName(quote)}</span>
            {quote?.sample ? <span className="shrink-0 text-[9px] text-amber/80">SMP</span> : null}
          </span>
          <span className={`whitespace-nowrap text-right ${flash}`}>
            <span className="text-[12px]">{price}</span>
            <span className={`ml-1.5 text-[10px] ${tone}`}>
              {move.net} {move.pct}
            </span>
            {compact ? <span className="ml-1.5 text-[10px] text-dim">CAP {capLabel(quote)}</span> : null}
          </span>
          <Sparkline values={quote?.sparkline ?? []} up={up} />
        </button>
        {compact && removable ? (
          <button type="button" className="shrink-0 px-0.5 text-[12px] leading-none text-dim hover:text-down" aria-label={`Remove ${symbol}`} onClick={() => removeTicker(symbol)}>
            ×
          </button>
        ) : null}
      </div>
      {compact ? null : (
        <div className="mt-1 grid grid-cols-[1fr_72px] items-center gap-2">
          <div className="space-y-1">
            <RangeTrack label="D" low={quote?.low ?? null} high={quote?.high ?? null} price={quote?.price ?? null} />
            <RangeTrack label="52" low={quote?.week52Low ?? null} high={quote?.week52High ?? null} price={quote?.price ?? null} />
          </div>
          <div className="text-right text-[10px] text-muted">
            <div>CAP {capLabel(quote)}</div>
            <div>VOL {formatCompact(quote?.volume ?? null, 1)}</div>
            <div className={quote?.volumeRatio && quote.volumeRatio > 1.5 ? "text-amber" : ""}>
              {quote?.volumeRatio ? `${quote.volumeRatio.toFixed(2)}x 30d` : "—"}
            </div>
            {removable ? (
              <button type="button" className="text-dim hover:text-down" onClick={() => removeTicker(symbol)}>
                remove
              </button>
            ) : null}
          </div>
        </div>
      )}
    </div>
  );
}

function SortHeader({
  label,
  sortId,
  active,
  dir,
  onSort,
  title,
}: {
  label: string;
  sortId: WatchSortKey;
  active: WatchSortKey;
  dir: "asc" | "desc";
  onSort: (key: WatchSortKey) => void;
  title?: string;
}) {
  const on = active === sortId;
  return (
    <button
      type="button"
      onClick={() => onSort(sortId)}
      className={on ? "text-amber" : "text-dim hover:text-foreground"}
      aria-sort={on ? (dir === "asc" ? "ascending" : "descending") : "none"}
      title={title}
    >
      {label}
      {on ? <span className="ml-0.5">{dir === "asc" ? "▲" : "▼"}</span> : null}
    </button>
  );
}

function sortValue(symbol: string, key: WatchSortKey, quotes: Record<string, Quote>, fx: Record<string, number>): number | string | null {
  const quote = quotes[symbol];
  if (key === "label") return (quote?.label ?? deskLabel(symbol)).toLowerCase();
  if (key === "last") return quote?.price ?? null;
  if (key === "change") return quote?.changePct ?? null;
  if (key === "volume") return quote?.volume ?? null;
  if (key === "cap") return usdMarketCap(quote, fx);
  return null;
}

function capLabel(quote: Quote | undefined): string {
  if (!quote || quote.marketCap == null) return "—";
  const figure = formatCompact(quote.marketCap, 1);
  const currency = quote.currency?.trim();
  return currency && currency.toUpperCase() !== "USD" ? `${figure} ${currency}` : figure;
}

export function Watchlist() {
  const { watchlist, addTicker, quoteMeta, quotes, symbol: active, selectTicker, density, setDensity, sortKey, sortDir, setSort } = useTerminal();
  const [fx, setFx] = useState<Record<string, number>>({});
  useEffect(() => {
    let cancel = false;
    api.quotes(CAP_FX_PAIRS).then((section) => {
      if (cancel) return;
      const rates: Record<string, number> = {};
      for (const quote of section.data) {
        if (quote.price != null && quote.price > 0) rates[quote.symbol] = quote.price;
      }
      setFx(rates);
    }).catch(() => {
      if (!cancel) setFx({});
    });
    return () => {
      cancel = true;
    };
  }, []);
  const [draft, setDraft] = useState("");
  const [query, setQuery] = useState("");
  const [book, setBook] = useState<"watchlist" | "asia">("watchlist");
  const [cursor, setCursor] = useState<{ key: string; index: number } | null>(null);
  const listRef = useRef<HTMLDivElement>(null);
  const asia = book === "asia";
  const bookSymbols: readonly string[] = asia ? ASIA_WATCHLIST : watchlist;
  const visible = useMemo(() => {
    const needle = query.trim().toLowerCase();
    const filtered = !needle
      ? bookSymbols
      : bookSymbols.filter((symbol) => {
          const quote = quotes[symbol];
          const label = (quote?.label ?? deskLabel(symbol)).toLowerCase();
          const name = (quote?.name ?? "").toLowerCase();
          return symbol.toLowerCase().includes(needle) || label.includes(needle) || name.includes(needle);
        });
    if (sortKey === "book") return filtered;
    const direction = sortDir === "asc" ? 1 : -1;
    return [...filtered].sort((a, b) => {
      const left = sortValue(a, sortKey, quotes, fx);
      const right = sortValue(b, sortKey, quotes, fx);
      if (left == null && right == null) return bookSymbols.indexOf(a) - bookSymbols.indexOf(b);
      if (left == null) return 1;
      if (right == null) return -1;
      if (typeof left === "string" && typeof right === "string") {
        const compared = left.localeCompare(right) * direction;
        return compared || bookSymbols.indexOf(a) - bookSymbols.indexOf(b);
      }
      const compared = (Number(left) - Number(right)) * direction;
      return compared || bookSymbols.indexOf(a) - bookSymbols.indexOf(b);
    });
  }, [bookSymbols, fx, query, quotes, sortDir, sortKey]);
  const breadth = useMemo(() => {
    let advancers = 0;
    let decliners = 0;
    let unchanged = 0;
    let sum = 0;
    let quoted = 0;
    for (const symbol of bookSymbols) {
      const quote = quotes[symbol];
      if (!quote || quote.status !== "ok" || quote.changePct == null) continue;
      if (!asia && !countsTowardBreadth(symbol, quote.assetClass)) continue;
      quoted += 1;
      sum += quote.changePct;
      if (quote.changePct > 0) advancers += 1;
      else if (quote.changePct < 0) decliners += 1;
      else unchanged += 1;
    }
    return { advancers, decliners, unchanged, quoted, average: quoted ? sum / quoted : null };
  }, [asia, bookSymbols, quotes]);
  function exportCsv() {
    const day = new Date().toISOString().slice(0, 10);
    downloadCsv(
      `lawrence-terminal-${asia ? "asia-" : ""}watchlist-${day}.csv`,
      ["Symbol", "Name", "Currency", "Last", "Change", "ChangePct", "Volume", "MarketCap", "AsOf"],
      visible.map((symbol) => {
        const quote = quotes[symbol];
        return [
          symbol,
          quote?.name ?? "",
          quote?.currency ?? "",
          quote?.price ?? null,
          quote?.change ?? null,
          quote?.changePct ?? null,
          quote?.volume ?? null,
          quote?.marketCap ?? null,
          quote?.asOf ?? "",
        ];
      }),
    );
  }
  const cursorKey = `${book}\n${query}\n${sortKey}\n${sortDir}\n${query.trim() ? "" : active}`;
  const fallback = query.trim() ? 0 : visible.indexOf(active);
  const rawHighlight = cursor?.key === cursorKey ? cursor.index : fallback;
  const highlight = rawHighlight < 0 ? -1 : Math.min(rawHighlight, Math.max(visible.length - 1, 0));
  const highlightedSymbol = highlight >= 0 ? (visible[highlight] ?? "") : "";

  useEffect(() => {
    if (!highlightedSymbol) return;
    listRef.current?.querySelector<HTMLElement>(`[data-idx="${CSS.escape(highlightedSymbol)}"]`)?.scrollIntoView({ block: "nearest" });
  }, [highlightedSymbol, query, sortDir, sortKey]);

  function moveHighlight(delta: number) {
    const max = Math.max(visible.length - 1, 0);
    const start = highlight < 0 ? (delta > 0 ? -1 : 0) : highlight;
    const next = Math.min(Math.max(start + delta, 0), max);
    setCursor({ key: cursorKey, index: next });
  }

  function onFindKey(event: KeyboardEvent<HTMLInputElement>) {
    if (event.key === "ArrowDown") {
      event.preventDefault();
      moveHighlight(1);
      return;
    }
    if (event.key === "ArrowUp") {
      event.preventDefault();
      moveHighlight(-1);
      return;
    }
    if (event.key === "Enter") {
      event.preventDefault();
      const symbol = visible[highlight];
      if (symbol) selectTicker(symbol);
      return;
    }
    if (event.key === "Escape" && query) {
      event.preventDefault();
      event.stopPropagation();
      setQuery("");
    }
  }

  return (
    <PanelFrame
      code="MON"
      title="Watchlist"
      right={<span className="text-[10px] text-dim">{quoteMeta?.source ?? ""}</span>}
    >
      <div className="absolute inset-0 flex flex-col">
        <div className="flex shrink-0 items-center gap-1 border-b border-border px-2 py-0.5 text-[10px] uppercase tracking-wide" role="tablist" aria-label="Watchlist books">
          <button
            type="button"
            role="tab"
            aria-selected={!asia}
            className={!asia ? "px-1 text-amber" : "px-1 text-dim hover:text-foreground"}
            onClick={() => setBook("watchlist")}
          >
            Watchlist
          </button>
          <button
            type="button"
            role="tab"
            aria-selected={asia}
            className={asia ? "px-1 text-amber" : "px-1 text-dim hover:text-foreground"}
            onClick={() => setBook("asia")}
          >
            ASIA
          </button>
        </div>
        <div className="flex shrink-0 items-center gap-1 border-b border-border px-1.5 py-1">
          <Input
            value={query}
            onChange={(event) => setQuery(event.target.value)}
            onKeyDown={onFindKey}
            placeholder="Find ticker or name"
            aria-label="Find ticker or name"
            role="combobox"
            aria-autocomplete="list"
            aria-expanded={visible.length > 0}
            aria-controls="watchlist-rows"
            aria-activedescendant={visible[highlight] ? `watch-row-${visible[highlight]}` : undefined}
            autoComplete="off"
            spellCheck={false}
            className="h-7"
          />
          <div className="flex shrink-0 text-[10px]">
            <button type="button" className={density === "compact" ? "px-1 text-amber" : "px-1 text-dim"} onClick={() => setDensity("compact")}>
              Compact
            </button>
            <button type="button" className={density === "full" ? "px-1 text-amber" : "px-1 text-dim"} onClick={() => setDensity("full")}>
              Full
            </button>
            <button type="button" className="px-1 text-dim hover:text-amber" onClick={exportCsv} aria-label="Export watchlist CSV">
              CSV
            </button>
          </div>
        </div>
        <div className="flex shrink-0 items-center gap-2 border-b border-border px-2 py-0.5 text-[10px]" data-testid="watchlist-breadth">
          <span className="text-up">ADV {breadth.quoted ? breadth.advancers : "—"}</span>
          <span className="text-down">DEC {breadth.quoted ? breadth.decliners : "—"}</span>
          <span className="text-muted">UNC {breadth.quoted ? breadth.unchanged : "—"}</span>
          <span className="text-dim">AVG {breadth.average == null ? "—" : formatPct(breadth.average, 2)}</span>
          <span className="ml-auto text-dim">{breadth.quoted ? `${breadth.quoted} quoted` : "—"}</span>
        </div>
        <div className="flex shrink-0 items-center gap-2 border-b border-border px-2 py-0.5 text-[9px] uppercase tracking-wide" data-testid="watchlist-sort">
          <SortHeader label="Ticker" sortId="label" active={sortKey} dir={sortDir} onSort={setSort} />
          <span className="ml-auto flex items-center gap-2">
            <SortHeader label="Last" sortId="last" active={sortKey} dir={sortDir} onSort={setSort} />
            <SortHeader label="Chg%" sortId="change" active={sortKey} dir={sortDir} onSort={setSort} />
            {density === "full" || sortKey === "volume" ? <SortHeader label="Vol" sortId="volume" active={sortKey} dir={sortDir} onSort={setSort} /> : null}
            <SortHeader label="Cap" sortId="cap" active={sortKey} dir={sortDir} onSort={setSort} title="Sort by USD market cap. The figure is the quote-currency market cap." />
          </span>
          <button
            type="button"
            onClick={() => setSort("book")}
            className={sortKey === "book" ? "text-amber" : "text-dim hover:text-foreground"}
            aria-pressed={sortKey === "book"}
          >
            Book
          </button>
        </div>
        <div id="watchlist-rows" ref={listRef} className="min-h-0 flex-1 overflow-auto" role="listbox" aria-label={asia ? "Asia watchlist" : "Watchlist"}>
          {visible.length === 0 ? <div className="px-2 py-3 text-[11px] text-dim">No match</div> : null}
          {visible.map((symbol, index) => (
            <Row
              key={symbol}
              symbol={symbol}
              highlighted={index === highlight}
              compact={density === "compact"}
              removable={!asia}
              blankMissing={asia}
            />
          ))}
        </div>
        <form
          className="shrink-0 border-t border-border bg-panel p-2"
          onSubmit={(event) => {
            event.preventDefault();
            void addTicker(draft).then(() => setDraft(""));
          }}
        >
          <Input
            value={draft}
            onChange={(event) => setDraft(event.target.value)}
            placeholder="Add NVDA, 0700.HK, ^HSI, USDHKD=X"
            aria-label="Add ticker"
          />
        </form>
      </div>
    </PanelFrame>
  );
}
