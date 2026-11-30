import { useEffect, useMemo, useRef, useState, type KeyboardEvent } from "react";
import { useTerminal } from "../context/TerminalContext.tsx";
import { formatCompact, formatMove, formatPrice, toneClass } from "../lib/format.ts";
import type { Quote } from "../types.ts";
import { PanelFrame, RangeTrack, Sparkline, useFlash } from "./bits.tsx";
import { Input } from "./ui/input.tsx";

function bloombergLabel(symbol: string): string {
  if (symbol.endsWith(".HK")) {
    const core = symbol.slice(0, -3).replace(/^0+/, "") || "0";
    return `${core} HK`;
  }
  if (symbol.endsWith(".L")) return `${symbol.slice(0, -2)} LN`;
  if (symbol.endsWith(".AS")) return `${symbol.slice(0, -3)} NA`;
  if (symbol.endsWith(".DE")) return `${symbol.slice(0, -3)} GR`;
  if (symbol.endsWith(".PA")) return `${symbol.slice(0, -3)} FP`;
  if (symbol.endsWith(".T")) return `${symbol.slice(0, -2)} JP`;
  if (symbol.startsWith("^")) return `${symbol.slice(1)} Index`;
  if (symbol.endsWith("=X")) return `${symbol.slice(0, -2)} Curncy`;
  if (symbol.endsWith("=F")) return `${symbol.slice(0, -2)} Comdty`;
  if (symbol.endsWith("-USD")) return `${symbol.slice(0, -4)} Curncy`;
  return `${symbol} US`;
}

function displayName(quote: Quote | undefined): string {
  if (!quote) return "Loading";
  return quote.name || "—";
}

function Row({ symbol, highlighted, compact }: { symbol: string; highlighted: boolean; compact: boolean }) {
  const { quotes, symbol: active, selectTicker, removeTicker } = useTerminal();
  const quote = quotes[symbol];
  const flash = useFlash(quote?.price);
  const move = formatMove(quote ?? { change: null, changePct: null, assetClass: "equity" });
  const up = (quote?.change ?? 0) >= 0;
  const tone = toneClass(move.tone);
  const price = quote?.status === "unavailable" ? "NO DATA" : formatPrice(quote?.price, quote?.assetClass);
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
          </span>
          <Sparkline values={quote?.sparkline ?? []} up={up} />
        </button>
        {compact ? (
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
            <div>VOL {formatCompact(quote?.volume ?? null, 1)}</div>
            <div className={quote?.volumeRatio && quote.volumeRatio > 1.5 ? "text-amber" : ""}>
              {quote?.volumeRatio ? `${quote.volumeRatio.toFixed(2)}x 30d` : "—"}
            </div>
            <button type="button" className="text-dim hover:text-down" onClick={() => removeTicker(symbol)}>
              remove
            </button>
          </div>
        </div>
      )}
    </div>
  );
}

export function Watchlist() {
  const { watchlist, addTicker, quoteMeta, quotes, symbol: active, selectTicker, density, setDensity } = useTerminal();
  const [draft, setDraft] = useState("");
  const [query, setQuery] = useState("");
  const [cursor, setCursor] = useState<{ key: string; index: number } | null>(null);
  const listRef = useRef<HTMLDivElement>(null);
  const filtering = query.trim().length > 0;
  const visible = useMemo(() => {
    const needle = query.trim().toLowerCase();
    if (!needle) return watchlist;
    return watchlist.filter((symbol) => {
      const quote = quotes[symbol];
      const label = (quote?.label ?? bloombergLabel(symbol)).toLowerCase();
      const name = (quote?.name ?? "").toLowerCase();
      return symbol.toLowerCase().includes(needle) || label.includes(needle) || name.includes(needle);
    });
  }, [query, quotes, watchlist]);
  const countLabel = filtering ? `${visible.length} of ${watchlist.length}` : String(watchlist.length);
  const cursorKey = `${query}\n${query.trim() ? "" : active}`;
  const fallback = query.trim() ? 0 : Math.max(watchlist.indexOf(active), 0);
  const rawHighlight = cursor?.key === cursorKey ? cursor.index : fallback;
  const highlight = Math.min(rawHighlight, Math.max(visible.length - 1, 0));
  const highlightedSymbol = visible[highlight] ?? "";

  useEffect(() => {
    if (!highlightedSymbol) return;
    listRef.current?.querySelector<HTMLElement>(`[data-idx="${CSS.escape(highlightedSymbol)}"]`)?.scrollIntoView({ block: "nearest" });
  }, [highlightedSymbol, query]);

  function moveHighlight(delta: number) {
    const max = Math.max(visible.length - 1, 0);
    const next = Math.min(Math.max(highlight + delta, 0), max);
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
      extra={<span className="text-[10px] text-amber">{countLabel}</span>}
      right={<span className="text-[10px] text-dim">{quoteMeta?.source ?? ""}</span>}
    >
      <div className="absolute inset-0 flex flex-col">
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
          </div>
        </div>
        <div id="watchlist-rows" ref={listRef} className="min-h-0 flex-1 overflow-auto" role="listbox" aria-label="Watchlist">
          {visible.length === 0 ? <div className="px-2 py-3 text-[11px] text-dim">No match</div> : null}
          {visible.map((symbol, index) => (
            <Row key={symbol} symbol={symbol} highlighted={index === highlight} compact={density === "compact"} />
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
