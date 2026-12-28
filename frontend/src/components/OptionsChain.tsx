import { useCallback, useEffect, useMemo, useState } from "react";
import { useTerminal } from "../context/TerminalContext.tsx";
import { api } from "../lib/api.ts";
import { formatPrice } from "../lib/format.ts";
import type { Meta, OptionChainBoard, OptionContract } from "../types.ts";
import { EmptyNote, PanelFrame, SourcePill } from "./bits.tsx";

function cell(value: number | null | undefined, digits = 2): string {
  if (value == null || Number.isNaN(value)) return "—";
  return value.toLocaleString("en-US", { minimumFractionDigits: digits, maximumFractionDigits: digits });
}

function ChainTable({ title, rows }: { title: string; rows: OptionContract[] }) {
  return (
    <section className="min-w-0">
      <div className="mb-1 text-[10px] uppercase tracking-[0.14em] text-amber">{title}</div>
      <div className="overflow-auto border border-border">
        <table className="w-full text-[12px]">
          <thead className="text-dim">
            <tr>
              {["Strike", "Last", "Bid", "Ask", "Vol", "OI", "IV"].map((label) => (
                <th key={label} className="px-2 py-1 text-right font-normal first:text-left">{label}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.map((row) => (
              <tr key={`${row.side}-${row.contract ?? row.strike}`} className={`border-t border-border ${row.inTheMoney ? "bg-white/[0.03]" : ""}`}>
                <td className="px-2 py-1 text-left">{cell(row.strike)}</td>
                <td className="px-2 py-1 text-right">{cell(row.last)}</td>
                <td className="px-2 py-1 text-right">{cell(row.bid)}</td>
                <td className="px-2 py-1 text-right">{cell(row.ask)}</td>
                <td className="px-2 py-1 text-right">{row.volume == null ? "—" : Math.round(row.volume).toLocaleString("en-US")}</td>
                <td className="px-2 py-1 text-right">{row.openInterest == null ? "—" : Math.round(row.openInterest).toLocaleString("en-US")}</td>
                <td className="px-2 py-1 text-right">{row.impliedVolatility == null ? "—" : `${row.impliedVolatility.toFixed(1)}%`}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}

export function OptionsChain() {
  const { symbol, refreshing } = useTerminal();
  const [board, setBoard] = useState<OptionChainBoard | null>(null);
  const [meta, setMeta] = useState<Meta | null>(null);
  const [expiry, setExpiry] = useState<string>("");
  const [error, setError] = useState<string | null>(null);

  const load = useCallback((nextExpiry?: string) => {
    setError(null);
    api.options(symbol, nextExpiry || undefined).then((section) => {
      setBoard(section.data);
      setMeta(section.meta);
      if (section.data.expiry) setExpiry(section.data.expiry);
    }).catch(() => {
      setError("The options feed did not respond.");
    });
  }, [symbol]);

  useEffect(() => {
    load();
  }, [load]);

  useEffect(() => {
    if (!refreshing) load(expiry || undefined);
  }, [expiry, load, refreshing]);

  useEffect(() => {
    if (!board?.available || board.underlying != null) return;
    const timer = window.setTimeout(() => load(expiry || undefined), 2500);
    return () => window.clearTimeout(timer);
  }, [board, expiry, load]);

  const calls = useMemo(() => board?.calls ?? [], [board]);
  const puts = useMemo(() => board?.puts ?? [], [board]);

  return (
    <PanelFrame code="OMON" title={`${symbol} options chain`} right={<SourcePill meta={meta} />}>
      <div className="space-y-3 p-2">
        {board?.available && board.expiries.length ? (
          <label className="flex items-center gap-2 text-[12px] text-muted">
            Expiry
            <select
              className="border border-border bg-background px-2 py-1 text-[12px] text-foreground"
              value={expiry}
              onChange={(event) => {
                const next = event.target.value;
                setExpiry(next);
                load(next);
              }}
            >
              {board.expiries.map((item) => (
                <option key={item} value={item}>{item}</option>
              ))}
            </select>
            <span>Spot {formatPrice(board.underlying)}</span>
          </label>
        ) : null}
        {error ? <EmptyNote>{error}</EmptyNote> : null}
        {!board && !error ? <EmptyNote>LOAD</EmptyNote> : null}
        {board && !board.available ? (
          <EmptyNote>{board.reason || `Options quotes are unavailable for ${board.symbol}.`}</EmptyNote>
        ) : null}
        {board?.available ? (
          <div className="grid gap-3 xl:grid-cols-2">
            <ChainTable title="Calls" rows={calls} />
            <ChainTable title="Puts" rows={puts} />
          </div>
        ) : null}
        {board?.note ? <p className="text-[11px] leading-relaxed text-dim">{board.note}</p> : null}
      </div>
    </PanelFrame>
  );
}
