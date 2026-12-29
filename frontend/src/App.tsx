import { useEffect } from "react";
import { Group, Panel, Separator } from "react-resizable-panels";
import { BriefDialog, HelpDialog } from "./components/BriefDialog.tsx";
import { CommandBar } from "./components/CommandBar.tsx";
import { FunctionStrip } from "./components/FunctionStrip.tsx";
import { MarketDashboard, MarketMovers } from "./components/MarketDashboard.tsx";
import { MarketPanel } from "./components/MarketPanel.tsx";
import { NewsDrawer, NewsWire } from "./components/NewsWire.tsx";
import { Workspace } from "./components/Workspace.tsx";
import { useMobile } from "./lib/useMobile.ts";
import { TerminalProvider, useTerminal } from "./context/TerminalContext.tsx";
import { formatPrice, relativeTime, stamp } from "./lib/format.ts";
import { marketState } from "./lib/session.ts";

function StatusBar() {
  const { layout, setLayout, linked, setLinked, quoteMeta, newsMeta, providers, banner, loading, symbol, func, activeQuote } = useTerminal();
  return (
    <footer className="relative z-20 flex h-6 shrink-0 items-center gap-3 border-t border-border bg-background px-2 text-[10px] text-dim">
      <span className="text-amber">{symbol}</span>
      <span>&lt;{func}&gt;</span>
      <span>{activeQuote ? formatPrice(activeQuote.price, activeQuote.assetClass) : "—"}</span>
      <span data-testid="quote-state" title={activeQuote?.asOf ? stamp(activeQuote.asOf) : ""}>
        {activeQuote?.status === "unavailable"
          ? "UNAVAILABLE"
          : activeQuote
            ? `${marketState(symbol, activeQuote.exchange)} · ${activeQuote.asOf ? relativeTime(activeQuote.asOf) : "—"}`
            : "—"}
      </span>
      <span className="hidden md:inline">MKT {providers?.market ?? "yfinance"}</span>
      <span className="hidden md:inline">QUOTES {quoteMeta?.source ?? (loading ? "LOAD" : "—")}</span>
      <span className="hidden lg:inline">NEWS {newsMeta?.source ?? "—"}</span>
      <button type="button" className={linked ? "text-amber" : ""} onClick={() => setLinked(!linked)}>
        {linked ? "LINKED" : "UNLINKED"}
      </button>
      <span className="ml-auto hidden items-center gap-1 sm:flex">
        {[1, 2, 3, 4].map((item) => (
          <button key={item} type="button" onClick={() => setLayout(item as 1 | 2 | 3 | 4)} className={layout === item ? "text-amber" : ""}>
            {item}
          </button>
        ))}
      </span>
      <span className="hidden xl:inline">/ command · F2-F9 functions · CB COT · movers · 1-4 layout · R refresh · ? help</span>
      {banner ? <span className="max-w-[40%] truncate text-amber">{banner}</span> : null}
    </footer>
  );
}

const FUNCTION_KEYS: Record<string, "DES" | "GP" | "FA" | "N" | "DVD" | "EE" | "ANR" | "ECO"> = {
  F2: "DES",
  F3: "GP",
  F4: "FA",
  F5: "N",
  F6: "DVD",
  F7: "EE",
  F8: "ANR",
  F9: "ECO",
};

function Hotkeys() {
  const { setLayout, setFunc, refresh, focusCommand, setHelpOpen, setBriefOpen, setActiveNews } = useTerminal();
  useEffect(() => {
    const onKey = (event: KeyboardEvent) => {
      const target = event.target as HTMLElement | null;
      const typing = target && (target.tagName === "INPUT" || target.tagName === "TEXTAREA" || target.isContentEditable);
      if (event.key === "Escape") {
        setBriefOpen(false);
        setHelpOpen(false);
        setActiveNews(null);
        if (typing && target instanceof HTMLElement) target.blur();
        return;
      }
      if (typing) return;
      const fn = FUNCTION_KEYS[event.key];
      if (fn && !event.metaKey && !event.ctrlKey && !event.altKey) {
        event.preventDefault();
        setFunc(fn);
        return;
      }
      if (event.key === "/") {
        event.preventDefault();
        focusCommand();
      } else if ((event.key === "r" || event.key === "R") && !event.metaKey && !event.ctrlKey) {
        event.preventDefault();
        void refresh();
      } else if (event.key >= "1" && event.key <= "4" && !event.metaKey && !event.ctrlKey && !event.altKey) {
        setLayout(Number(event.key) as 1 | 2 | 3 | 4);
      } else if (event.key === "?") {
        setHelpOpen(true);
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [focusCommand, refresh, setActiveNews, setBriefOpen, setFunc, setHelpOpen, setLayout]);
  return null;
}

function Title() {
  const { symbol, activeQuote } = useTerminal();
  useEffect(() => {
    document.title = activeQuote?.price != null ? `${symbol} ${formatPrice(activeQuote.price, activeQuote.assetClass)} · Lawrence's Terminal` : "Lawrence's Terminal";
  }, [activeQuote, symbol]);
  return null;
}

function DeskBody() {
  const { layout, func } = useTerminal();
  const mobile = useMobile();
  const tallNewsRail = !mobile && layout === 3;
  if (tallNewsRail) {
    return (
      <Group orientation="horizontal" className="h-full min-h-0" style={{ height: "100%" }} id="layout-3-news">
        <Panel id="desk" defaultSize="66%" minSize="48%" className="h-full min-h-0">
          <div className="flex h-full min-h-0 flex-col">
            <div className="min-h-0 flex-1">
              <Workspace />
            </div>
            <MarketPanel />
          </div>
        </Panel>
        <Separator className="w-1" />
        <Panel id="rail" defaultSize="34%" minSize="26%" className="h-full min-h-0">
          {func === "N" ? <NewsWire mode="full" /> : <NewsWire mode="rail" />}
        </Panel>
      </Group>
    );
  }
  return (
    <>
      <div className="min-h-0 flex-1">
        <Workspace />
      </div>
      <MarketPanel />
    </>
  );
}

function Shell() {
  return (
    <div className="flex h-full min-h-0 flex-col bg-background text-foreground">
      <Hotkeys />
      <Title />
      <CommandBar />
      <FunctionStrip />
      <MarketDashboard />
      <div className="flex min-h-0 flex-1 flex-col">
        <DeskBody />
      </div>
      <MarketMovers />
      <StatusBar />
      <BriefDialog />
      <HelpDialog />
      <NewsDrawer />
    </div>
  );
}

export default function App() {
  return (
    <TerminalProvider>
      <Shell />
    </TerminalProvider>
  );
}
