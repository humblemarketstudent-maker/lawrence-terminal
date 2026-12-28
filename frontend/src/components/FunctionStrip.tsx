import { useTerminal } from "../context/TerminalContext.tsx";
import { recentTicker } from "../lib/command.ts";
import type { FuncCode } from "../types.ts";

const TABS: Array<{ code: FuncCode; key: string }> = [
  { code: "DES", key: "F2" },
  { code: "GP", key: "F3" },
  { code: "FA", key: "F4" },
  { code: "N", key: "F5" },
  { code: "DVD", key: "F6" },
  { code: "EE", key: "F7" },
  { code: "ANR", key: "F8" },
  { code: "OMON", key: "" },
];

export function FunctionStrip() {
  const { func, setFunc, recents, selectTicker, symbol } = useTerminal();
  return (
    <div className="flex h-7 shrink-0 items-center gap-2 overflow-x-auto border-b border-border bg-background px-2" data-testid="function-strip">
      <div role="tablist" aria-label="Functions" className="flex shrink-0 items-center">
        {TABS.map((tab) => {
          const active = func === tab.code;
          return (
            <button
              key={tab.code}
              type="button"
              role="tab"
              aria-selected={active}
              title={`${tab.code} (${tab.key})`}
              onClick={() => setFunc(tab.code)}
              className={`px-1.5 font-mono text-[11px] ${active ? "text-amber" : "text-muted hover:text-foreground"}`}
            >
              {tab.code}
              {tab.key ? <span className="ml-1 text-[9px] text-dim">{tab.key}</span> : null}
            </button>
          );
        })}
      </div>
      {recents.length > 0 ? (
        <div className="flex min-w-0 flex-1 items-center gap-1 overflow-hidden border-l border-border pl-2" data-testid="recents" aria-label="Recent symbols">
          <span className="shrink-0 text-[9px] uppercase tracking-[0.14em] text-dim">Recents</span>
          {recents.map((item) => {
            const ticker = recentTicker(item);
            if (!ticker) return null;
            return (
              <button
                key={ticker}
                type="button"
                onClick={() => selectTicker(ticker)}
                className={`shrink-0 font-mono text-[11px] ${ticker === symbol ? "text-amber" : "text-muted hover:text-foreground"}`}
              >
                {ticker}
              </button>
            );
          })}
        </div>
      ) : null}
    </div>
  );
}
