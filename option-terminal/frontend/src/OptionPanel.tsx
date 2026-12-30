import { IvSmileChart } from "./IvSmileChart.tsx";
import { dataFreshnessLabel, formatInt, formatIv, formatPct, formatPrice, tone } from "./format.ts";
import type { Panel } from "./types.ts";

function formatStrike(kind: "index" | "stock", value: number): string {
  if (kind === "index" && Number.isInteger(value)) return value.toLocaleString("en-US");
  return value.toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 3 });
}

function blankPrice(value: number | null | undefined): string {
  if (value == null || Number.isNaN(value)) return "";
  return formatPrice(value);
}

function blankIv(value: number | null | undefined): string {
  if (value == null || Number.isNaN(value)) return "";
  return formatIv(value);
}

function blankInt(value: number | null | undefined): string {
  if (value == null || Number.isNaN(value)) return "";
  return formatInt(value);
}

export function OptionPanel({
  panel,
  disconnected,
  onOpen,
  onExpiry,
  onEnlargeGraph,
}: {
  panel: Panel;
  disconnected: boolean;
  onOpen: () => void;
  onExpiry: (expiry: string) => void;
  onEnlargeGraph: () => void;
}) {
  const quote = panel.quote;
  const options = panel.options;
  const emptyIv = disconnected
    ? "Trader Workstation is not connected. No implied volatility is plotted."
    : "IBKR did not publish implied volatility for this expiry. No IV points are plotted.";
  const expiryLabel = options.expiry?.label ?? "";

  return (
    <article className="flex min-h-0 flex-1 flex-col border border-border bg-panel">
      <div className="flex flex-wrap items-end justify-between gap-3 border-b border-border px-3 py-2">
        <div>
          <div className="text-[13px] text-amber">
            {panel.underlying.display} · {panel.underlying.exchange} {panel.underlying.conid}
          </div>
          <div className="text-[12px] text-dim">{panel.underlying.name}</div>
        </div>
        <div className="text-right">
          <div className="text-[22px] leading-none">{quote.price == null ? "" : formatPrice(quote.price)}</div>
          <div className={`text-[11px] ${tone(quote.change)}`}>{quote.changePct == null ? "" : formatPct(quote.changePct)}</div>
          {!disconnected && quote.marketDataStatus ? (
            <div className={`text-[11px] ${quote.marketDataStatus === "REALTIME" ? "text-up" : "text-down"}`}>
              {dataFreshnessLabel(true, quote.marketDataStatus)}
            </div>
          ) : null}
        </div>
        <button
          type="button"
          className="h-8 border border-border px-3 text-[12px] text-amber"
          onClick={onOpen}
        >
          Chart, news, info
        </button>
      </div>

      <div className="flex flex-wrap items-center gap-3 border-b border-border px-3 py-2">
        <label className="flex min-w-[240px] flex-1 items-center gap-2 text-[11px] text-muted">
          <span className="uppercase tracking-[0.12em] text-amber">Expiry</span>
          <select
            aria-label={`${panel.underlying.display} expiry`}
            value={options.expiry?.id ?? ""}
            disabled={!options.expiries.length}
            onChange={(event) => onExpiry(event.target.value)}
            className="h-8 min-w-0 flex-1 border border-border bg-background px-2 text-[12px] text-foreground outline-none focus:border-amber disabled:text-dim"
          >
            {options.expiries.length ? (
              options.expiries.map((item) => (
                <option key={item.id} value={item.id}>
                  {item.label}
                </option>
              ))
            ) : (
              <option value="">{disconnected ? "Not connected" : options.reason === "Waiting for IBKR quotes." ? "Waiting" : "No expiries"}</option>
            )}
          </select>
        </label>
        <div className="text-[11px] text-dim">
          Calls on the left. Strike and expiry in the middle. Puts on the right.
          {panel.options.note.includes("within 10%") ? " Strikes within 10% of the IBKR underlying price." : ""}
        </div>
      </div>

      <div className="min-h-[160px] flex-1 overflow-auto">
        <table className="w-full border-collapse text-[12px]">
          <thead className="sticky top-0 bg-panel text-dim">
            <tr className="border-b border-border">
              <th className="px-2 py-1 text-center font-normal text-up" colSpan={6}>
                Calls
              </th>
              <th className="px-2 py-1 text-center font-normal text-amber" colSpan={2}>
                {expiryLabel || "Expiry"}
              </th>
              <th className="px-2 py-1 text-center font-normal text-down" colSpan={6}>
                Puts
              </th>
            </tr>
            <tr>
              <th className="px-2 py-1 text-right font-normal">Bid</th>
              <th className="px-2 py-1 text-right font-normal">Ask</th>
              <th className="px-2 py-1 text-right font-normal">Last</th>
              <th className="px-2 py-1 text-right font-normal">Volume</th>
              <th className="px-2 py-1 text-right font-normal">OI</th>
              <th className="px-2 py-1 text-right font-normal">IV</th>
              <th className="px-2 py-1 text-center font-normal text-amber">Strike</th>
              <th className="px-2 py-1 text-center font-normal text-amber">Expiry</th>
              <th className="px-2 py-1 text-left font-normal">Bid</th>
              <th className="px-2 py-1 text-left font-normal">Ask</th>
              <th className="px-2 py-1 text-left font-normal">Last</th>
              <th className="px-2 py-1 text-left font-normal">Volume</th>
              <th className="px-2 py-1 text-left font-normal">OI</th>
              <th className="px-2 py-1 text-left font-normal">IV</th>
            </tr>
          </thead>
          <tbody>
            {options.rows.length ? (
              options.rows.map((row) => (
                <tr key={row.strike} className="border-t border-border">
                  <td className="px-2 py-1 text-right">{blankPrice(row.call.bid)}</td>
                  <td className="px-2 py-1 text-right">{blankPrice(row.call.ask)}</td>
                  <td className="px-2 py-1 text-right">{blankPrice(row.call.last)}</td>
                  <td className="px-2 py-1 text-right">{blankInt(row.call.volume)}</td>
                  <td className="px-2 py-1 text-right">{blankInt(row.call.openInterest)}</td>
                  <td className="px-2 py-1 text-right">{blankIv(row.call.impliedVolatility)}</td>
                  <td className="px-2 py-1 text-center text-amber">{formatStrike(panel.underlying.kind, row.strike)}</td>
                  <td className="px-2 py-1 text-center text-dim">{expiryLabel}</td>
                  <td className="px-2 py-1 text-left">{blankPrice(row.put.bid)}</td>
                  <td className="px-2 py-1 text-left">{blankPrice(row.put.ask)}</td>
                  <td className="px-2 py-1 text-left">{blankPrice(row.put.last)}</td>
                  <td className="px-2 py-1 text-left">{blankInt(row.put.volume)}</td>
                  <td className="px-2 py-1 text-left">{blankInt(row.put.openInterest)}</td>
                  <td className="px-2 py-1 text-left">{blankIv(row.put.impliedVolatility)}</td>
                </tr>
              ))
            ) : (
              <tr>
                <td colSpan={14} className="px-3 py-8 text-center text-[12px] text-muted">
                  {options.reason || "Option quotes are blank."}
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>

      <div className="border-t border-border px-2 py-2">
        <IvSmileChart
          rows={options.rows}
          expiryLabel={options.expiry?.label ?? "No expiry"}
          spot={quote.price}
          formatStrike={(value) => formatStrike(panel.underlying.kind, value)}
          emptyMessage={emptyIv}
          onEnlarge={onEnlargeGraph}
        />
      </div>
    </article>
  );
}
