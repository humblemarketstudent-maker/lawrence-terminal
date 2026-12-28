import { useCallback, useEffect, useState } from "react";
import { useTerminal } from "../context/TerminalContext.tsx";
import { api } from "../lib/api.ts";
import { formatMove, formatPrice, toneClass } from "../lib/format.ts";
import type { IndexMonitorBoard, IndexMonitorRow, Meta } from "../types.ts";
import { EmptyNote, PanelFrame, SourcePill } from "./bits.tsx";

const REGIONS = ["Asia", "Americas", "Europe"] as const;

function Move({ row }: { row: IndexMonitorRow }) {
  if (row.status === "pending") return <span className="text-dim">LOAD</span>;
  if (row.status !== "ok") return <span className="text-amber">UNAVAILABLE</span>;
  const move = formatMove({ change: row.change, changePct: row.changePct, assetClass: "index" });
  return <span className={toneClass(move.tone)}>{move.net} {move.pct}</span>;
}

export function WorldIndexMonitor() {
  const { selectTicker, refreshing } = useTerminal();
  const [board, setBoard] = useState<IndexMonitorBoard | null>(null);
  const [meta, setMeta] = useState<Meta | null>(null);

  const load = useCallback(() => {
    api.indices().then((section) => {
      setBoard(section.data);
      setMeta(section.meta);
    }).catch(() => undefined);
  }, []);

  useEffect(() => {
    load();
    const timer = window.setInterval(load, 15000);
    return () => window.clearInterval(timer);
  }, [load]);

  useEffect(() => {
    if (!refreshing) load();
  }, [load, refreshing]);

  return (
    <PanelFrame code="WMI" title="World index monitor" right={<SourcePill meta={meta} />}>
      {!board ? <EmptyNote>LOAD</EmptyNote> : null}
      {board ? (
        <div className="space-y-3 p-2">
          {meta?.warning ? <div className="text-[11px] text-amber">{meta.warning}</div> : null}
          {REGIONS.map((region) => {
            const rows = board.rows.filter((row) => row.region === region);
            return (
              <section key={region}>
                <div className="mb-1 text-[10px] uppercase tracking-[0.14em] text-amber">{region}</div>
                <table className="w-full text-[12px]">
                  <thead className="text-dim">
                    <tr>
                      {["Index", "Symbol", "Last", "Change", "Prev"].map((label) => (
                        <th key={label} className="px-2 py-1 text-left font-normal">{label}</th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {rows.map((row) => (
                      <tr key={row.symbol} className="border-t border-border" title={row.reason ?? row.name}>
                        <td className="px-2 py-1">
                          <button type="button" className="text-amber" onClick={() => selectTicker(row.symbol)}>{row.name}</button>
                        </td>
                        <td className="px-2 py-1 text-muted">{row.symbol}</td>
                        <td className="px-2 py-1">{row.status === "ok" ? formatPrice(row.price, "index") : "—"}</td>
                        <td className="px-2 py-1"><Move row={row} /></td>
                        <td className="px-2 py-1 text-muted">{row.previousClose == null ? "—" : formatPrice(row.previousClose, "index")}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </section>
            );
          })}
          {board.omitted.length ? (
            <section>
              <div className="mb-1 text-[10px] uppercase tracking-[0.14em] text-dim">Left out</div>
              <ul className="space-y-1 text-[11px] text-muted">
                {board.omitted.map((row) => (
                  <li key={row.symbol}><span className="text-amber">{row.symbol}</span> · {row.reason}</li>
                ))}
              </ul>
            </section>
          ) : null}
          <p className="text-[11px] leading-relaxed text-dim">{board.note}</p>
        </div>
      ) : null}
    </PanelFrame>
  );
}
