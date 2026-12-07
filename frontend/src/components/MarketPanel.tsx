import { useEffect, useState } from "react";
import { useTerminal } from "../context/TerminalContext.tsx";
import { api } from "../lib/api.ts";
import { formatCompact, toneClass, toneOf } from "../lib/format.ts";
import type { CentralBankBoard, CommodityBoard, CotBoard, MarketCode, Meta } from "../types.ts";
import { SourcePill } from "./bits.tsx";

const TABS: Array<{ code: MarketCode; hint: string }> = [
  { code: "CMD", hint: "Commodity futures" },
  { code: "CB", hint: "Central banks" },
  { code: "COT", hint: "CFTC positioning" },
];

function blank(value: string | null | undefined): string {
  return value ? value : "—";
}

function px(value: number | null | undefined): string {
  if (value == null || Number.isNaN(value)) return "—";
  return value.toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 4 });
}

function signedPx(value: number | null | undefined): string {
  if (value == null || Number.isNaN(value)) return "—";
  const sign = value > 0 ? "+" : "";
  return `${sign}${value.toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 4 })}`;
}

function pct(value: number | null | undefined): string {
  if (value == null || Number.isNaN(value)) return "—";
  const sign = value > 0 ? "+" : "";
  return `${sign}${value.toFixed(2)}%`;
}

function contracts(value: number | null | undefined, signed = false): string {
  if (value == null || Number.isNaN(value)) return "—";
  const text = Math.abs(value).toLocaleString("en-US");
  if (!signed) return value < 0 ? `-${text}` : text;
  if (value > 0) return `+${text}`;
  if (value < 0) return `-${text}`;
  return "0";
}

function CmdView({ board }: { board: CommodityBoard | null }) {
  if (!board) return <div className="px-2 py-2 text-[11px] text-dim">LOAD</div>;
  return (
    <div className="min-h-0">
      <table className="w-full min-w-[860px] text-[11px]">
        <thead className="text-dim">
          <tr>
            {["Name", "Contract", "Last", "Change", "%", "Prior", "Low", "High", "Vol", "Venue"].map((label) => (
              <th key={label} className="px-2 py-1 text-left font-normal">{label}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {board.rows.map((row) => (
            <tr key={row.symbol} className="border-t border-border" title={row.reason ?? row.source}>
              <td className="px-2 py-1 text-amber">
                {row.name}
                <span className="ml-1 text-[9px] text-dim">FUT</span>
              </td>
              <td className="max-w-40 truncate px-2 py-1 text-muted">{blank(row.contract)} <span className="text-dim">{row.symbol}</span></td>
              <td className="px-2 py-1">{px(row.price)}</td>
              <td className={`px-2 py-1 ${toneClass(toneOf(row.change))}`}>{signedPx(row.change)}</td>
              <td className={`px-2 py-1 ${toneClass(toneOf(row.changePct))}`}>{pct(row.changePct)}</td>
              <td className="px-2 py-1 text-muted">{px(row.previousClose)}</td>
              <td className="px-2 py-1">{px(row.dayLow)}</td>
              <td className="px-2 py-1">{px(row.dayHigh)}</td>
              <td className="px-2 py-1 text-muted">{row.volume == null ? "—" : formatCompact(row.volume, 1)}</td>
              <td className="px-2 py-1 text-dim">{blank(row.venue)}{row.currency ? ` ${row.currency}` : ""}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <p className="px-2 py-1 text-[10px] leading-relaxed text-dim">{board.note}</p>
    </div>
  );
}

function CbView({ board }: { board: CentralBankBoard | null }) {
  if (!board) return <div className="px-2 py-2 text-[11px] text-dim">LOAD</div>;
  return (
    <div>
      <table className="w-full min-w-[920px] text-[11px]">
        <thead className="text-dim">
          <tr>
            {["Bank", "Policy", "Rate", "As of", "Next decision", "HKT", "Source"].map((label) => (
              <th key={label} className="px-2 py-1 text-left font-normal">{label}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {board.rows.map((row) => (
            <tr key={row.id} className="border-t border-border align-top" title={row.note ?? row.source}>
              <td className="px-2 py-1 text-amber">{row.bank}</td>
              <td className="px-2 py-1 text-muted">{row.rateLabel}</td>
              <td className="px-2 py-1">{blank(row.rateText)}</td>
              <td className="px-2 py-1 text-muted">{blank(row.asOf)}</td>
              <td className="px-2 py-1">{blank(row.nextDecision)}</td>
              <td className="px-2 py-1">{blank(row.nextHkt)}</td>
              <td className="max-w-56 px-2 py-1 text-[10px] text-dim">
                <div className="truncate">{row.source}</div>
                {row.note ? <div className="line-clamp-2 text-[10px] leading-snug">{row.note}</div> : null}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      <p className="px-2 py-1 text-[10px] leading-relaxed text-dim">{board.note}</p>
    </div>
  );
}

function CotView({ board }: { board: CotBoard | null }) {
  if (!board) return <div className="px-2 py-2 text-[11px] text-dim">LOAD</div>;
  return (
    <div>
      <div className="px-2 pt-1 text-[10px] text-muted">
        Positions as of {blank(board.reportDate)} · weekly, lagged · futures only
      </div>
      <table className="w-full min-w-[980px] text-[11px]">
        <thead className="text-dim">
          <tr>
            {["Name", "Group", "Book", "OI", "Long", "Short", "Spread", "Net", "Net chg", "Report"].map((label) => (
              <th key={label} className="px-2 py-1 text-left font-normal">{label}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {board.rows.map((row) => (
            <tr key={row.id} className="border-t border-border" title={[row.market, row.note, row.source].filter(Boolean).join(" · ")}>
              <td className="px-2 py-1 text-amber">{row.label}</td>
              <td className="px-2 py-1 text-muted">{row.group}</td>
              <td className="px-2 py-1 text-muted">{row.category}</td>
              <td className="px-2 py-1">{contracts(row.openInterest)}</td>
              <td className="px-2 py-1">{contracts(row.long)}</td>
              <td className="px-2 py-1">{contracts(row.short)}</td>
              <td className="px-2 py-1 text-muted">{contracts(row.spread)}</td>
              <td className={`px-2 py-1 ${toneClass(toneOf(row.net))}`}>{contracts(row.net, true)}</td>
              <td className={`px-2 py-1 ${toneClass(toneOf(row.netChange))}`}>{contracts(row.netChange, true)}</td>
              <td className="px-2 py-1 text-dim">{blank(row.reportDate)}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <p className="px-2 py-1 text-[10px] leading-relaxed text-dim">{board.note}</p>
    </div>
  );
}

export function MarketPanel() {
  const { marketView, setMarketView, refreshing } = useTerminal();
  const [cmd, setCmd] = useState<CommodityBoard | null>(null);
  const [cmdMeta, setCmdMeta] = useState<Meta | null>(null);
  const [cb, setCb] = useState<CentralBankBoard | null>(null);
  const [cbMeta, setCbMeta] = useState<Meta | null>(null);
  const [cot, setCot] = useState<CotBoard | null>(null);
  const [cotMeta, setCotMeta] = useState<Meta | null>(null);

  useEffect(() => {
    let cancel = false;
    const load = () => {
      api.cmd().then((section) => {
        if (cancel) return;
        setCmd(section.data);
        setCmdMeta(section.meta);
      }).catch(() => undefined);
      api.cb().then((section) => {
        if (cancel) return;
        setCb(section.data);
        setCbMeta(section.meta);
      }).catch(() => undefined);
      api.cot().then((section) => {
        if (cancel) return;
        setCot(section.data);
        setCotMeta(section.meta);
      }).catch(() => undefined);
    };
    load();
    const timer = window.setInterval(load, 60000);
    return () => {
      cancel = true;
      window.clearInterval(timer);
    };
  }, [refreshing]);

  const meta = marketView === "CMD" ? cmdMeta : marketView === "CB" ? cbMeta : cotMeta;
  const title = marketView === "CMD"
    ? "Commodity futures"
    : marketView === "CB"
      ? "Central banks"
      : "Commitment of traders";

  return (
    <section className="flex h-48 shrink-0 flex-col border-t border-border bg-panel" data-testid="market-panel">
      <header className="flex h-7 shrink-0 items-center gap-2 border-b border-border px-2">
        <div role="tablist" aria-label="Market functions" className="flex items-center">
          {TABS.map((tab) => {
            const active = marketView === tab.code;
            return (
              <button
                key={tab.code}
                type="button"
                role="tab"
                aria-selected={active}
                title={tab.hint}
                onClick={() => setMarketView(tab.code)}
                className={`px-1.5 font-mono text-[11px] ${active ? "text-amber" : "text-muted hover:text-foreground"}`}
              >
                {tab.code}
              </button>
            );
          })}
        </div>
        <span className="truncate text-[10px] uppercase tracking-[0.14em] text-muted">{title}</span>
        <div className="ml-auto"><SourcePill meta={meta} /></div>
      </header>
      <div className="min-h-0 flex-1 overflow-auto">
        {marketView === "CMD" ? <CmdView board={cmd} /> : null}
        {marketView === "CB" ? <CbView board={cb} /> : null}
        {marketView === "COT" ? <CotView board={cot} /> : null}
      </div>
    </section>
  );
}
