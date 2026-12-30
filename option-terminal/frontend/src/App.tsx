import { useCallback, useEffect, useRef, useState, type FormEvent } from "react";
import { api } from "./api.ts";
import { blankPanelFor, BOOK_CHOICES, disconnectedBoard } from "./blankBoard.ts";
import { dataFreshnessLabel, hktClock } from "./format.ts";
import { IvSmileChart } from "./IvSmileChart.tsx";
import { OptionPanel } from "./OptionPanel.tsx";
import type { IbkrConfig, IbkrStatus, Panel, UnderlyingView as View } from "./types.ts";
import { UnderlyingView } from "./UnderlyingView.tsx";

function formatStrike(kind: "index" | "stock", value: number): string {
  if (kind === "index" && Number.isInteger(value)) return value.toLocaleString("en-US");
  return value.toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 3 });
}

const CHECKING: IbkrStatus = {
  connected: false,
  transport: "tws",
  host: "127.0.0.1",
  port: 7497,
  label: "TWS paper 127.0.0.1:7497",
  detail: "Checking IBKR…",
  marketDataStatus: null,
};

function statusFromPanel(link: IbkrStatus, panel: Panel): IbkrStatus {
  const name = panel.quote.marketDataStatus || link.marketDataStatus || null;
  return { ...link, marketDataStatus: name };
}

export default function App() {
  const [selectedId, setSelectedId] = useState("HSI");
  const [panel, setPanel] = useState<Panel>(() => blankPanelFor("HSI"));
  const [ibkr, setIbkr] = useState<IbkrStatus>(CHECKING);
  const [config, setConfig] = useState<IbkrConfig | null>(null);
  const [view, setView] = useState<View | null>(null);
  const [graphOpen, setGraphOpen] = useState(false);
  const [command, setCommand] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [filling, setFilling] = useState(true);
  const [statusReady, setStatusReady] = useState(false);
  const [clock, setClock] = useState(() => hktClock());
  const [host, setHost] = useState("127.0.0.1");
  const [port, setPort] = useState("7497");
  const [transport, setTransport] = useState("tws");
  const loadGeneration = useRef(0);
  const selectedRef = useRef(selectedId);
  selectedRef.current = selectedId;

  const loadSelected = useCallback(async (id: string, expiry?: string, keepRows = false) => {
    const generation = loadGeneration.current + 1;
    loadGeneration.current = generation;
    setFilling(true);
    setError(null);
    if (!keepRows) setPanel(blankPanelFor(id));
    try {
      const status = await api.ibkrStatus();
      if (loadGeneration.current !== generation) return;
      setStatusReady(true);
      setIbkr(status);
      if (!status.connected) {
        setPanel({
          ...blankPanelFor(id),
          quote: { ...blankPanelFor(id).quote, note: disconnectedBoard().ibkr.detail },
          options: {
            ...blankPanelFor(id).options,
            reason: "Trader Workstation is not connected. Option quotes are blank.",
            note: "Trader Workstation is not connected. Option quotes are blank.",
          },
        });
        return;
      }
      let received = false;
      await api.panelEvents(id, expiry, (next) => {
        if (loadGeneration.current !== generation) return;
        received = true;
        setPanel(next);
        if (next.ibkr) setIbkr(statusFromPanel(next.ibkr, next));
        else setIbkr(statusFromPanel(status, next));
      });
      if (loadGeneration.current !== generation) return;
      if (!received) throw new Error("That option chain did not load from IBKR.");
    } catch {
      if (loadGeneration.current !== generation) return;
      setStatusReady(true);
      setPanel((current) => {
        if (keepRows && current.underlying.id === id && (current.quote.price != null || current.options.rows.length)) {
          return current;
        }
        return blankPanelFor(id);
      });
      setError("That option chain did not load from IBKR.");
    } finally {
      if (loadGeneration.current === generation) setFilling(false);
    }
  }, []);

  useEffect(() => {
    void (async () => {
      try {
        const nextConfig = await api.ibkrConfig();
        setConfig(nextConfig);
        setHost(nextConfig.host);
        setPort(String(nextConfig.port));
        setTransport(nextConfig.transport);
      } catch {
        setError("IBKR settings did not load.");
      }
      await loadSelected(selectedRef.current);
    })();
  }, [loadSelected]);

  useEffect(() => {
    const timer = window.setInterval(() => setClock(hktClock()), 1000);
    return () => window.clearInterval(timer);
  }, []);

  useEffect(() => {
    const timer = window.setInterval(() => {
      if (view) {
        void api.underlying(view.underlying.id).then(setView).catch(() => undefined);
      } else {
        void loadSelected(selectedRef.current, undefined, true);
      }
    }, 30000);
    return () => window.clearInterval(timer);
  }, [loadSelected, view]);

  async function chooseUnderlying(id: string) {
    setSelectedId(id);
    setView(null);
    setGraphOpen(false);
    await loadSelected(id);
  }

  async function openUnderlying(id: string) {
    setLoading(true);
    setError(null);
    setGraphOpen(false);
    try {
      setView(await api.underlying(id));
    } catch {
      setError("That underlying view did not load.");
    } finally {
      setLoading(false);
    }
  }

  async function changeExpiry(expiry: string) {
    await loadSelected(selectedId, expiry);
  }

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    const typed = command.trim();
    if (!typed) return;
    try {
      const hit = await api.resolve(typed);
      setCommand(hit.id);
      await chooseUnderlying(hit.id);
    } catch {
      setError("That code is not on the Option Terminal book. Use HSI, HSCEI, HSTECH, 700, 9988, 1810, 3690, or 5.");
    }
  }

  async function saveConfig(event: FormEvent) {
    event.preventDefault();
    setLoading(true);
    setError(null);
    try {
      const saved = await api.saveIbkrConfig({
        transport,
        host: host.trim() || "127.0.0.1",
        port: Number(port),
        clientId: config?.clientId ?? 19,
      });
      setConfig(saved.config);
      setView(null);
      setGraphOpen(false);
      await loadSelected(selectedId);
    } catch {
      setError("IBKR host or port was not accepted.");
    } finally {
      setLoading(false);
    }
  }

  const disconnected = statusReady && !ibkr.connected;
  const dataStatus = panel.quote.marketDataStatus || ibkr.marketDataStatus || null;
  const freshness = !statusReady ? "CHECKING" : dataFreshnessLabel(!disconnected, dataStatus);
  const live = freshness === "LIVE";

  return (
    <div className="flex h-full min-h-0 flex-col bg-background text-foreground">
      <header className="shrink-0 border-b border-border bg-panel">
        <div className="flex flex-wrap items-center gap-3 px-3 py-2">
          <div className="shrink-0">
            <div className="text-[13px] font-semibold tracking-[0.18em] text-amber">OPTION TERMINAL</div>
            <div className="text-[10px] text-dim">One Hong Kong option chain</div>
          </div>
          <label className="flex items-center gap-2 text-[11px] text-muted">
            <span className="uppercase tracking-[0.12em] text-amber">Underlying</span>
            <select
              aria-label="Underlying"
              value={selectedId}
              onChange={(event) => void chooseUnderlying(event.target.value)}
              className="h-8 border border-border bg-background px-2 text-[12px] text-foreground outline-none focus:border-amber"
            >
              {BOOK_CHOICES.map((item) => (
                <option key={item.id} value={item.id}>
                  {item.label}
                </option>
              ))}
            </select>
          </label>
          <form className="flex min-w-0 flex-1 items-center gap-2" onSubmit={(event) => void onSubmit(event)}>
            <input
              value={command}
              onChange={(event) => setCommand(event.target.value)}
              placeholder="HSI  ·  700  ·  5"
              className="h-8 min-w-0 flex-1 border border-border bg-background px-2 text-[13px] outline-none placeholder:text-dim focus:border-amber"
              aria-label="Underlying code"
            />
            <button type="submit" className="h-8 border border-amber bg-amber px-3 text-[12px] text-background">
              GO
            </button>
            <button
              type="button"
              className="h-8 border border-border px-3 text-[12px] text-amber"
              onClick={() => {
                setView(null);
                void loadSelected(selectedId, panel.options.expiry?.id, true);
              }}
            >
              REFRESH
            </button>
          </form>
          <div className="text-right leading-tight">
            <div className="text-[11px]">{clock} HKT</div>
            <div className={`text-[12px] font-semibold ${live ? "text-up" : "text-down"}`}>{freshness}</div>
          </div>
        </div>

        <form className="flex flex-wrap items-center gap-2 border-t border-border px-3 py-2 text-[11px]" onSubmit={(event) => void saveConfig(event)}>
          <span className="uppercase tracking-[0.14em] text-amber">IBKR</span>
          <select
            aria-label="IBKR transport"
            value={transport}
            onChange={(event) => {
              const next = event.target.value;
              setTransport(next);
              if (next === "tws" && port === "5000") setPort("7497");
              if (next === "cpgateway" && (port === "7496" || port === "7497")) setPort("5000");
            }}
            className="h-7 border border-border bg-background px-2"
          >
            <option value="tws">TWS paper 7497 / live 7496</option>
            <option value="cpgateway">Client Portal Gateway</option>
          </select>
          <input
            aria-label="IBKR host"
            value={host}
            onChange={(event) => setHost(event.target.value)}
            className="h-7 w-36 border border-border bg-background px-2"
          />
          <input
            aria-label="IBKR port"
            value={port}
            onChange={(event) => setPort(event.target.value)}
            className="h-7 w-20 border border-border bg-background px-2"
          />
          <button type="submit" className="h-7 border border-border px-2 text-amber">
            APPLY
          </button>
          <span className={disconnected || !live ? "text-down" : "text-up"}>{ibkr.detail || "Checking IBKR…"}</span>
        </form>

        <div className="flex h-5 items-center px-3 text-[10px] text-dim">
          {error ? <span className="text-down">{error}</span> : <span>Choose one underlying. The chain fills in as IBKR quotes arrive. Quotes stay blank while IBKR is down.</span>}
          {loading || filling ? <span className="ml-auto text-amber">LOAD</span> : null}
        </div>
      </header>

      <main className="flex min-h-0 flex-1 flex-col overflow-auto p-2">
        {view ? (
          <UnderlyingView view={view} onBack={() => setView(null)} />
        ) : graphOpen ? (
          <div className="flex min-h-0 flex-1 flex-col">
            <div className={`mb-2 border px-3 py-2 text-[13px] font-semibold ${live ? "border-up/40 bg-up/10 text-up" : "border-down/40 bg-down/10 text-down"}`}>
              {!statusReady
                ? "Checking IBKR. This graph fills in as quotes arrive."
                : disconnected
                  ? "NOT CONNECTED. Trader Workstation is not connected. Option quotes are blank."
                  : freshness === "LIVE"
                    ? "LIVE. IBKR reports REALTIME market data."
                    : freshness === "DELAYED"
                      ? "DELAYED. These are IBKR delayed quotes, not live."
                      : freshness === "FROZEN"
                        ? "FROZEN. These IBKR quotes are not live."
                        : "Trader Workstation is connected. Waiting for IBKR market-data status."}
            </div>
            <div className="mb-2 text-[13px] text-amber">
              {panel.underlying.display} · {panel.underlying.exchange} {panel.underlying.conid}
            </div>
            <IvSmileChart
              rows={panel.options.rows}
              expiryLabel={panel.options.expiry?.label ?? "No expiry"}
              spot={panel.quote.price}
              formatStrike={(value) => formatStrike(panel.underlying.kind, value)}
              emptyMessage={
                disconnected
                  ? "Trader Workstation is not connected. No implied volatility is plotted."
                  : "IBKR did not publish implied volatility for this expiry. No IV points are plotted."
              }
              size="panel"
              onBack={() => setGraphOpen(false)}
            />
          </div>
        ) : (
          <>
            <div className={`mb-2 border px-3 py-2 text-[13px] font-semibold ${live ? "border-up/40 bg-up/10 text-up" : "border-down/40 bg-down/10 text-down"}`}>
              {!statusReady
                ? "Checking IBKR. This chain fills in as quotes arrive."
                : disconnected
                  ? "NOT CONNECTED. Trader Workstation is not connected. Option quotes are blank."
                  : freshness === "LIVE"
                    ? "LIVE. IBKR reports REALTIME market data."
                    : freshness === "DELAYED"
                      ? "DELAYED. These are IBKR delayed quotes, not live."
                      : freshness === "FROZEN"
                        ? "FROZEN. These IBKR quotes are not live."
                        : "Trader Workstation is connected. Waiting for IBKR market-data status."}
            </div>
            <OptionPanel
              panel={panel}
              disconnected={disconnected}
              onOpen={() => void openUnderlying(panel.underlying.id)}
              onExpiry={(expiry) => void changeExpiry(expiry)}
              onEnlargeGraph={() => setGraphOpen(true)}
            />
          </>
        )}
      </main>

      <footer className="flex h-6 shrink-0 items-center gap-3 border-t border-border px-2 text-[10px] text-dim">
        <span className="text-amber">{view?.underlying.display ?? panel.underlying.display}</span>
        <span>{ibkr.label}</span>
        <span className={disconnected || !live ? "text-down" : "text-up"}>{freshness}</span>
        <span className="ml-auto">IBKR option quotes only · no HKEX delayed option fallback</span>
      </footer>
    </div>
  );
}
