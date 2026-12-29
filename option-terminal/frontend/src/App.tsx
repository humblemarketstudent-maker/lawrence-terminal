import { useCallback, useEffect, useState, type FormEvent } from "react";
import { api } from "./api.ts";
import { blankBoard } from "./blankBoard.ts";
import { dataFreshnessLabel, hktClock } from "./format.ts";
import { OptionPanel } from "./OptionPanel.tsx";
import type { Board, IbkrConfig, Panel, UnderlyingView as View } from "./types.ts";
import { UnderlyingView } from "./UnderlyingView.tsx";

export default function App() {
  const [board, setBoard] = useState<Board | null>(() => blankBoard());
  const [config, setConfig] = useState<IbkrConfig | null>(null);
  const [view, setView] = useState<View | null>(null);
  const [command, setCommand] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [clock, setClock] = useState(() => hktClock());
  const [host, setHost] = useState("127.0.0.1");
  const [port, setPort] = useState("7497");
  const [transport, setTransport] = useState("tws");

  const loadBoard = useCallback(async () => {
    const next = await api.board();
    setBoard(next);
    return next;
  }, []);

  useEffect(() => {
    void (async () => {
      try {
        const [nextBoard, nextConfig] = await Promise.all([api.board(), api.ibkrConfig()]);
        setBoard(nextBoard);
        setConfig(nextConfig);
        setHost(nextConfig.host);
        setPort(String(nextConfig.port));
        setTransport(nextConfig.transport);
      } catch {
        setBoard(blankBoard());
        setError("Option Terminal did not load.");
      } finally {
        setLoading(false);
      }
    })();
  }, []);

  useEffect(() => {
    const timer = window.setInterval(() => setClock(hktClock()), 1000);
    return () => window.clearInterval(timer);
  }, []);

  useEffect(() => {
    const timer = window.setInterval(() => {
      if (view) {
        void api.underlying(view.underlying.id).then(setView).catch(() => undefined);
      } else {
        void loadBoard().catch(() => undefined);
      }
    }, 30000);
    return () => window.clearInterval(timer);
  }, [loadBoard, view]);

  async function openUnderlying(id: string) {
    setLoading(true);
    setError(null);
    try {
      setView(await api.underlying(id));
    } catch {
      setError("That underlying view did not load.");
    } finally {
      setLoading(false);
    }
  }

  async function changeExpiry(panel: Panel, expiry: string) {
    try {
      const next = await api.panel(panel.underlying.id, expiry);
      setBoard((current) => {
        if (!current) return current;
        return {
          ...current,
          panels: current.panels.map((row) => (row.underlying.id === next.underlying.id ? next : row)),
        };
      });
    } catch {
      setError("That expiry did not load from IBKR.");
    }
  }

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    const typed = command.trim();
    if (!typed) return;
    try {
      const hit = await api.resolve(typed);
      setCommand(hit.id);
      await openUnderlying(hit.id);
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
      await loadBoard();
    } catch {
      setError("IBKR host or port was not accepted.");
    } finally {
      setLoading(false);
    }
  }

  const disconnected = !board?.ibkr.connected;
  const dataStatus = board?.ibkr.marketDataStatus || null;
  const freshness = dataFreshnessLabel(!disconnected, dataStatus);
  const live = freshness === "LIVE";

  return (
    <div className="flex h-full min-h-0 flex-col bg-background text-foreground">
      <header className="shrink-0 border-b border-border bg-panel">
        <div className="flex flex-wrap items-center gap-3 px-3 py-2">
          <div className="shrink-0">
            <div className="text-[13px] font-semibold tracking-[0.18em] text-amber">OPTION TERMINAL</div>
            <div className="text-[10px] text-dim">Eight Hong Kong option chains</div>
          </div>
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
                void loadBoard();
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
          <span className={disconnected || !live ? "text-down" : "text-up"}>{board?.ibkr.detail || "Checking IBKR…"}</span>
        </form>

        <div className="flex h-5 items-center px-3 text-[10px] text-dim">
          {error ? <span className="text-down">{error}</span> : <span>Eight panels stay on screen. Click a panel for the underlying. Quotes stay blank while IBKR is down.</span>}
          {loading ? <span className="ml-auto text-amber">LOAD</span> : null}
        </div>
      </header>

      <main className="min-h-0 flex-1 overflow-auto">
        {view ? (
          <UnderlyingView view={view} onBack={() => setView(null)} />
        ) : (
          <>
          <div className={`mx-2 mt-2 border px-3 py-2 text-[13px] font-semibold ${live ? "border-up/40 bg-up/10 text-up" : "border-down/40 bg-down/10 text-down"}`}>
            {disconnected
              ? "NOT CONNECTED. Trader Workstation is not connected. Option quotes are blank."
              : freshness === "LIVE"
                ? "LIVE. IBKR reports REALTIME market data."
                : freshness === "DELAYED"
                  ? "DELAYED. These are IBKR delayed quotes, not live."
                  : freshness === "FROZEN"
                    ? "FROZEN. These IBKR quotes are not live."
                    : "Trader Workstation is connected. Waiting for IBKR market-data status."}
          </div>
          <div className="grid gap-2 p-2 md:grid-cols-2 xl:grid-cols-4">
            {(board?.panels ?? []).map((panel) => (
              <OptionPanel
                key={panel.underlying.id}
                panel={panel}
                disconnected={disconnected}
                onOpen={() => void openUnderlying(panel.underlying.id)}
                onExpiry={(expiry) => void changeExpiry(panel, expiry)}
              />
            ))}
          </div>
          </>
        )}
      </main>

      <footer className="flex h-6 shrink-0 items-center gap-3 border-t border-border px-2 text-[10px] text-dim">
        <span className="text-amber">{view?.underlying.display ?? "8 panels"}</span>
        <span>{board?.ibkr.label ?? "IBKR"}</span>
        <span className={disconnected || !live ? "text-down" : "text-up"}>
          {freshness}
        </span>
        <span className="ml-auto">IBKR option quotes only · no HKEX delayed option fallback</span>
      </footer>
    </div>
  );
}
