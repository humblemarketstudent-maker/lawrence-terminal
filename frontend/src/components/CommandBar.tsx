import { useEffect, useMemo, useState } from "react";
import { useTerminal } from "../context/TerminalContext.tsx";
import { api } from "../lib/api.ts";
import { parseCommand } from "../lib/command.ts";
import { hktClock } from "../lib/session.ts";
import { buildSuggestions } from "../lib/suggest.ts";
import type { SearchHit } from "../types.ts";
import { Button } from "./ui/button.tsx";

const EMPTY_HITS: SearchHit[] = [];

function sessionOpen(timeZone: string, start: number, end: number, now: Date) {
  const parts = new Intl.DateTimeFormat("en-US", {
    timeZone,
    hour: "2-digit",
    minute: "2-digit",
    hourCycle: "h23",
    weekday: "short",
  }).formatToParts(now);
  const weekday = parts.find((part) => part.type === "weekday")?.value;
  if (weekday === "Sat" || weekday === "Sun") return false;
  const hour = Number(parts.find((part) => part.type === "hour")?.value ?? "0");
  const minute = Number(parts.find((part) => part.type === "minute")?.value ?? "0");
  const value = hour + minute / 60;
  return value >= start && value < end;
}

export function CommandBar() {
  const { commandRef, runCommand, openBrief, setFunc, symbol, func, refreshing, watchlist, quotes } = useTerminal();
  const [value, setValue] = useState(`${symbol} <${func}>`);
  const [open, setOpen] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [cursor, setCursor] = useState(0);
  const [picked, setPicked] = useState(false);
  const [history, setHistory] = useState<string[]>([]);
  const [historyIndex, setHistoryIndex] = useState(-1);
  const [catalog, setCatalog] = useState<SearchHit[]>([]);
  const [now, setNow] = useState(() => new Date());

  useEffect(() => {
    const timer = window.setInterval(() => setNow(new Date()), 1000);
    return () => window.clearInterval(timer);
  }, []);

  useEffect(() => {
    setValue((current) => (document.activeElement === commandRef.current ? current : `${symbol} <${func}>`));
  }, [symbol, func, commandRef]);

  const queryNeedle = value.replace(/<[^>]*>/g, " ").replace(/\s+/g, " ").trim();
  const catalogHits = queryNeedle.length < 2 ? EMPTY_HITS : catalog;

  useEffect(() => {
    if (queryNeedle.length < 2) return;
    let cancel = false;
    const timer = window.setTimeout(() => {
      api.search(queryNeedle).then((hits) => {
        if (!cancel) setCatalog(hits);
      }).catch(() => {
        if (!cancel) setCatalog([]);
      });
    }, 160);
    return () => {
      cancel = true;
      window.clearTimeout(timer);
    };
  }, [queryNeedle]);

  const suggestionList = useMemo(
    () => buildSuggestions(value, symbol, watchlist, quotes, catalogHits),
    [catalogHits, quotes, symbol, value, watchlist],
  );
  const suggestions = suggestionList.items;
  const safeCursor = Math.min(cursor, Math.max(suggestions.length - 1, 0));

  const sessions = [
    ["US", sessionOpen("America/New_York", 9.5, 16, now)],
    ["EU", sessionOpen("Europe/London", 8, 16.5, now)],
    ["HK", sessionOpen("Asia/Hong_Kong", 9.5, 16, now)],
  ] as const;

  function commit(text: string) {
    const result = runCommand(text);
    if (result) {
      setError(result);
      return;
    }
    setError(null);
    setHistory((current) => [text, ...current.filter((item) => item !== text)].slice(0, 20));
    setHistoryIndex(-1);
    const parsed = parseCommand(text);
    if (!("error" in parsed) && parsed.func !== "BRIEF" && parsed.func !== "CMD" && parsed.func !== "CB" && parsed.func !== "COT") {
      setValue(text.toUpperCase());
    }
    setOpen(false);
  }

  const utc = now.toISOString().slice(11, 19);
  const hkt = hktClock(now);

  return (
    <header className="relative z-30 shrink-0 border-b border-border bg-background">
      <div className="flex h-12 items-center gap-3 px-2">
        <div className="flex items-center gap-2 pr-1">
          <span className="grid h-7 w-7 place-items-center bg-amber font-mono text-sm font-semibold text-background">A</span>
          <div className="leading-none">
            <div className="text-[13px] font-semibold tracking-[0.18em] text-amber">APEX</div>
            <div className="text-[9px] tracking-[0.22em] text-muted">TERMINAL</div>
          </div>
        </div>
        <div className="relative min-w-0 flex-1">
          <span className="pointer-events-none absolute left-2 top-1/2 -translate-y-1/2 text-amber">&gt;</span>
          <input
            ref={commandRef}
            value={value}
            aria-label="Command bar"
            spellCheck={false}
            placeholder="Type a ticker, e.g. AAPL"
            onFocus={() => setOpen(true)}
            onBlur={() => window.setTimeout(() => setOpen(false), 120)}
            onChange={(event) => {
              setValue(event.target.value);
              setError(null);
              setCursor(0);
              setPicked(false);
              setOpen(true);
            }}
            onKeyDown={(event) => {
              if (event.key === "ArrowDown") {
                event.preventDefault();
                setOpen(true);
                setPicked(true);
                setCursor(Math.min(suggestions.length - 1, safeCursor + 1));
              } else if (event.key === "ArrowUp") {
                event.preventDefault();
                if (open && safeCursor > 0) {
                  setPicked(true);
                  setCursor(safeCursor - 1);
                } else if (history.length) {
                  const next = Math.min(history.length - 1, historyIndex + 1);
                  setHistoryIndex(next);
                  setValue(history[next] ?? value);
                  setOpen(false);
                }
              } else if (event.key === "Enter") {
                event.preventDefault();
                const highlighted = open ? suggestions[safeCursor] : undefined;
                const typed = value.trim();
                commit(highlighted && (picked || typed.length < 2 || suggestionList.matched) ? highlighted.text : value);
              } else if (event.key === "Escape") {
                setOpen(false);
                event.currentTarget.blur();
              } else if (event.key === "Tab" && suggestions[safeCursor]) {
                event.preventDefault();
                setValue(suggestions[safeCursor].text);
                setOpen(true);
              }
            }}
            className="h-8 w-full border border-border bg-panel pl-6 pr-2 font-mono text-[13px] text-foreground outline-none placeholder:text-dim focus:border-amber"
          />
          {open ? (
            <ul className="absolute left-0 right-0 top-9 z-40 border border-border bg-panel">
              {suggestions.map((item, index) => (
                  <li key={item.text}>
                    <button
                      type="button"
                      onMouseDown={(event) => event.preventDefault()}
                      onMouseEnter={() => {
                        setPicked(true);
                        setCursor(index);
                      }}
                      onClick={() => commit(item.text)}
                      className={`flex w-full items-center gap-3 px-2 py-1 text-left text-[12px] ${index === safeCursor ? "bg-amber/10 text-amber" : "text-foreground"}`}
                    >
                      <span className="w-44 shrink-0 truncate">{item.text}</span>
                      <span className="min-w-0 flex-1 truncate text-[10px] text-muted">{item.name ? `${item.name} · ` : ""}{item.hint}</span>
                    </button>
                  </li>
                ))}
            </ul>
          ) : null}
        </div>
        <div className="hidden items-center gap-3 lg:flex">
          {sessions.map(([label, openSession]) => (
            <span key={label} className="flex items-center gap-1 text-[10px] text-muted">
              <span className={`h-1.5 w-1.5 ${openSession ? "bg-up" : "bg-down"}`} />
              {label}
            </span>
          ))}
          <div className="text-right leading-tight" data-testid="clock-hkt">
            <div className="text-[11px] text-foreground">{hkt} HKT</div>
            <div className="text-[10px] text-dim">{utc} UTC</div>
          </div>
        </div>
        <button
          type="button"
          title="ECO (F9)"
          onClick={() => setFunc("ECO")}
          className={`shrink-0 px-1.5 font-mono text-[11px] ${func === "ECO" ? "text-amber" : "text-muted hover:text-foreground"}`}
        >
          ECO
          <span className="ml-1 text-[9px] text-dim">F9</span>
        </button>
        <Button variant="amber" onClick={() => void openBrief()}>
          Brief
        </Button>
      </div>
      <div className="flex h-5 items-center px-3 text-[10px] text-dim">
        {error ? <span className="text-down">{error}</span> : <span>Type a ticker and Enter for the tear sheet · DES · GP · FA · N · DVD · EE · ANR · ECO on the right · CMD CB COT in the bottom panel · / to focus</span>}
        {refreshing ? <span className="ml-auto text-amber">REFRESH</span> : null}
      </div>
      {refreshing ? (
        <div className="relative h-px overflow-hidden bg-border">
          <div className="loadbar absolute inset-y-0 w-1/3 bg-amber" />
        </div>
      ) : null}
    </header>
  );
}
