import { useEffect, useState } from "react";
import { useTerminal } from "../context/TerminalContext.tsx";
import { api } from "../lib/api.ts";
import { formatCompact, formatPrice } from "../lib/format.ts";
import type { Meta, ResearchBoard } from "../types.ts";
import { EmptyNote, PanelFrame, SourcePill } from "./bits.tsx";

const cache = new Map<string, { board: ResearchBoard; meta: Meta }>();

function useResearch(symbol: string) {
  const [loaded, setLoaded] = useState<{ symbol: string; board: ResearchBoard; meta: Meta } | null>(null);
  const [failedSymbol, setFailedSymbol] = useState<string | null>(null);
  useEffect(() => {
    let cancel = false;
    api
      .research(symbol)
      .then((section) => {
        if (cancel) return;
        cache.set(symbol, { board: section.data, meta: section.meta });
        setLoaded({ symbol, board: section.data, meta: section.meta });
      })
      .catch(() => {
        if (!cancel) setFailedSymbol(symbol);
      });
    return () => {
      cancel = true;
    };
  }, [symbol]);
  const hit = loaded?.symbol === symbol ? loaded : cache.get(symbol);
  return {
    board: hit?.board ?? null,
    meta: hit?.meta ?? null,
    failed: failedSymbol === symbol && !hit,
  };
}

function dash(value: string | number | null | undefined): string {
  if (value == null || value === "") return "—";
  return String(value);
}

function num(value: number | null | undefined, digits = 2): string {
  if (value == null || Number.isNaN(value)) return "—";
  return value.toFixed(digits);
}

function Stat({ label, value, title }: { label: string; value: string; title?: string }) {
  return (
    <div className="border border-border px-2 py-1.5" title={title}>
      <div className="text-[9px] uppercase tracking-wide text-dim">{label}</div>
      <div className="truncate text-[13px]">{value}</div>
    </div>
  );
}

export function DividendsPanel() {
  const { symbol } = useTerminal();
  const { board, meta, failed } = useResearch(symbol);
  const data = board?.dividends;
  return (
    <PanelFrame code="DVD" title={`${symbol} · Dividends`} extra={data?.currency ? <span className="text-[10px] text-dim">{data.currency}</span> : null} right={<SourcePill meta={meta} />}>
      {!data && !failed ? <EmptyNote>Loading dividends.</EmptyNote> : null}
      {failed && !data ? <EmptyNote>Dividend feed did not respond.</EmptyNote> : null}
      {data ? (
        <div className="space-y-3 p-3">
          <div className="grid grid-cols-2 gap-2 text-[12px] sm:grid-cols-3 xl:grid-cols-5">
            <Stat label="Trail yield" value={data.yieldPct == null ? "—" : `${data.yieldPct.toFixed(2)}%`} />
            <Stat label="Indicated rate" value={num(data.annualRate)} />
            <Stat label="Last dividend" value={num(data.lastAmount)} />
            <Stat label="Ex-date" value={dash(data.lastExDate)} />
            <Stat label="Pay date" value={dash(data.payDate)} />
          </div>
          <div>
            <div className="mb-1 text-[10px] uppercase tracking-[0.14em] text-amber">Dividend history</div>
            {data.history.length === 0 ? <div className="text-[12px] text-muted">—</div> : (
              <table className="w-full max-w-md text-[11px]">
                <thead className="text-dim">
                  <tr>
                    <th className="px-2 py-1 text-left font-normal">Ex-date</th>
                    <th className="px-2 py-1 text-right font-normal">Amount</th>
                  </tr>
                </thead>
                <tbody>
                  {data.history.map((row) => (
                    <tr key={row.exDate} className="border-t border-border">
                      <td className="px-2 py-1">{row.exDate}</td>
                      <td className="px-2 py-1 text-right">{row.amount.toFixed(4)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </div>
          {meta?.warning ? <div className="text-[10px] text-amber">{meta.warning}</div> : null}
        </div>
      ) : null}
    </PanelFrame>
  );
}

export function EstimatesPanel() {
  const { symbol } = useTerminal();
  const { board, meta, failed } = useResearch(symbol);
  const data = board?.earnings;
  return (
    <PanelFrame code="EE" title={`${symbol} · Earnings estimates`} extra={data?.currency ? <span className="text-[10px] text-dim">{data.currency}</span> : null} right={<SourcePill meta={meta} />}>
      {!data && !failed ? <EmptyNote>Loading estimates.</EmptyNote> : null}
      {failed && !data ? <EmptyNote>Estimate feed did not respond.</EmptyNote> : null}
      {data ? (
        <div className="space-y-3 p-3">
          <div className="grid grid-cols-2 gap-2 text-[12px] sm:grid-cols-3">
            <Stat label="Next earnings" value={dash(data.nextDate)} />
            <Stat label="Hong Kong time" value={dash(data.nextTime)} title={data.nextSourceTime ?? undefined} />
            <Stat label="Source clock" value={dash(data.nextSourceTime)} />
          </div>
          <div>
            <div className="mb-1 text-[10px] uppercase tracking-[0.14em] text-amber">Forward estimates</div>
            {data.estimates.length === 0 ? <div className="text-[12px] text-muted">—</div> : (
              <div className="overflow-auto">
                <table className="w-full min-w-[640px] text-[11px]">
                  <thead className="text-dim">
                    <tr>
                      {["Period", "EPS avg", "Low", "High", "YoY", "Revenue avg", "Analysts"].map((label) => (
                        <th key={label} className="px-2 py-1 text-right font-normal first:text-left">{label}</th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {data.estimates.map((row) => (
                      <tr key={row.period} className="border-t border-border">
                        <td className="px-2 py-1">{row.label}</td>
                        <td className="px-2 py-1 text-right">{num(row.epsAvg)}</td>
                        <td className="px-2 py-1 text-right">{num(row.epsLow)}</td>
                        <td className="px-2 py-1 text-right">{num(row.epsHigh)}</td>
                        <td className="px-2 py-1 text-right">{row.growthPct == null ? "—" : `${row.growthPct.toFixed(1)}%`}</td>
                        <td className="px-2 py-1 text-right">{formatCompact(row.revenueAvg)}</td>
                        <td className="px-2 py-1 text-right">{dash(row.analysts)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
          <div>
            <div className="mb-1 text-[10px] uppercase tracking-[0.14em] text-amber">Recent surprise</div>
            {data.surprises.length === 0 ? <div className="text-[12px] text-muted">—</div> : (
              <table className="w-full max-w-xl text-[11px]">
                <thead className="text-dim">
                  <tr>
                    {["Date", "Estimate", "Actual", "Surprise"].map((label) => (
                      <th key={label} className="px-2 py-1 text-right font-normal first:text-left">{label}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {data.surprises.map((row) => (
                    <tr key={row.date} className="border-t border-border">
                      <td className="px-2 py-1">{row.date}</td>
                      <td className="px-2 py-1 text-right">{num(row.epsEstimate)}</td>
                      <td className="px-2 py-1 text-right">{num(row.epsActual)}</td>
                      <td className="px-2 py-1 text-right">{row.surprisePct == null ? "—" : `${row.surprisePct.toFixed(2)}%`}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </div>
          {meta?.warning ? <div className="text-[10px] text-amber">{meta.warning}</div> : null}
        </div>
      ) : null}
    </PanelFrame>
  );
}

export function AnalystPanel() {
  const { symbol } = useTerminal();
  const { board, meta, failed } = useResearch(symbol);
  const data = board?.analyst;
  return (
    <PanelFrame code="ANR" title={`${symbol} · Analyst recommendations`} extra={data?.currency ? <span className="text-[10px] text-dim">{data.currency}</span> : null} right={<SourcePill meta={meta} />}>
      {!data && !failed ? <EmptyNote>Loading recommendations.</EmptyNote> : null}
      {failed && !data ? <EmptyNote>Recommendation feed did not respond.</EmptyNote> : null}
      {data ? (
        <div className="space-y-3 p-3">
          <div className="grid grid-cols-2 gap-2 text-[12px] sm:grid-cols-3 xl:grid-cols-6">
            <Stat label="Consensus" value={dash(data.consensus)} />
            <Stat label="Mean score" value={num(data.meanScore)} title="Yahoo scale: 1 strong buy to 5 strong sell" />
            <Stat label="Analysts" value={dash(data.analysts)} />
            <Stat label="Target low" value={formatPrice(data.targetLow)} />
            <Stat label="Target mean" value={formatPrice(data.targetMean)} />
            <Stat label="Target high" value={formatPrice(data.targetHigh)} />
          </div>
          <Stat label="Target median" value={formatPrice(data.targetMedian)} />
          <div>
            <div className="mb-1 text-[10px] uppercase tracking-[0.14em] text-amber">Rating mix</div>
            {data.ratings.length === 0 ? <div className="text-[12px] text-muted">—</div> : (
              <table className="w-full max-w-3xl text-[11px]">
                <thead className="text-dim">
                  <tr>
                    {["Period", "Strong buy", "Buy", "Hold", "Sell", "Strong sell"].map((label) => (
                      <th key={label} className="px-2 py-1 text-right font-normal first:text-left">{label}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {data.ratings.map((row) => (
                    <tr key={row.period} className="border-t border-border">
                      <td className="px-2 py-1">{row.label}</td>
                      <td className="px-2 py-1 text-right">{dash(row.strongBuy)}</td>
                      <td className="px-2 py-1 text-right">{dash(row.buy)}</td>
                      <td className="px-2 py-1 text-right">{dash(row.hold)}</td>
                      <td className="px-2 py-1 text-right">{dash(row.sell)}</td>
                      <td className="px-2 py-1 text-right">{dash(row.strongSell)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </div>
          {meta?.warning ? <div className="text-[10px] text-amber">{meta.warning}</div> : null}
        </div>
      ) : null}
    </PanelFrame>
  );
}
