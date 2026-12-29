import { IvSmileChart } from "./IvSmileChart.tsx";
import { dataFreshnessLabel, formatInt, formatIv, formatPct, formatPrice, tone } from "./format.ts";
import type { Panel } from "./types.ts";

function formatStrike(kind: "index" | "stock", value: number): string {
  if (kind === "index" && Number.isInteger(value)) return value.toLocaleString("en-US");
  return value.toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 3 });
}

export function OptionPanel({
  panel,
  disconnected,
  onOpen,
  onExpiry,
}: {
  panel: Panel;
  disconnected: boolean;
  onOpen: () => void;
  onExpiry: (expiry: string) => void;
}) {
  const quote = panel.quote;
  const options = panel.options;
  const emptyIv = disconnected
    ? "Trader Workstation is not connected. No implied volatility is plotted."
    : "IBKR did not publish implied volatility for this expiry. No IV points are plotted.";

  return (
    <article
      className="flex min-h-[420px] min-w-0 cursor-pointer flex-col border border-border bg-panel"
      onClick={onOpen}
      onKeyDown={(event) => {
        if (event.key === "Enter" || event.key === " ") {
          event.preventDefault();
          onOpen();
        }
      }}
      role="button"
      tabIndex={0}
    >
      <div className="border-b border-border px-2 py-2 text-left hover:bg-white/[0.03]">
        <div className="flex items-start justify-between gap-2">
          <div className="min-w-0">
            <div className="text-[12px] text-amber">
              {panel.underlying.display} · {panel.underlying.exchange} {panel.underlying.conid}
            </div>
            <div className="truncate text-[11px] text-dim">{panel.underlying.name}</div>
          </div>
          <div className="text-right">
            <div className="text-[16px] leading-none">{quote.price == null ? "—" : formatPrice(quote.price)}</div>
            <div className={`text-[10px] ${tone(quote.change)}`}>{formatPct(quote.changePct)}</div>
            {!disconnected && quote.marketDataStatus ? (
              <div className={`text-[10px] ${quote.marketDataStatus === "REALTIME" ? "text-up" : "text-down"}`}>
                {dataFreshnessLabel(true, quote.marketDataStatus)}
              </div>
            ) : null}
          </div>
        </div>
        <div className="mt-1 text-[10px] text-dim">Click for chart, news, info, and trading</div>
      </div>

      <div className="flex items-center gap-2 border-b border-border px-2 py-1">
        <label className="flex min-w-0 flex-1 items-center gap-2 text-[10px] text-muted">
          <span className="uppercase tracking-[0.12em] text-amber">Expiry</span>
          <select
            aria-label={`${panel.underlying.display} expiry`}
            value={options.expiry?.id ?? ""}
            disabled={!options.expiries.length}
            onClick={(event) => event.stopPropagation()}
            onKeyDown={(event) => event.stopPropagation()}
            onChange={(event) => onExpiry(event.target.value)}
            className="h-7 min-w-0 flex-1 border border-border bg-background px-1 text-[11px] text-foreground outline-none focus:border-amber disabled:text-dim"
          >
            {options.expiries.length ? (
              options.expiries.map((item) => (
                <option key={item.id} value={item.id}>
                  {item.label}
                </option>
              ))
            ) : (
              <option value="">{disconnected ? "Not connected" : "No expiries"}</option>
            )}
          </select>
        </label>
      </div>

      <div className="px-1 pt-1">
        <IvSmileChart
          rows={options.rows}
          expiryLabel={options.expiry?.label ?? "No expiry"}
          spot={quote.price}
          formatStrike={(value) => formatStrike(panel.underlying.kind, value)}
          emptyMessage={emptyIv}
          compact
        />
      </div>

      <div className="min-h-0 flex-1 overflow-auto px-1 pb-1">
        <table className="w-full border-collapse text-[10px]">
          <thead className="sticky top-0 bg-panel text-dim">
            <tr>
              <th className="px-1 py-1 text-right font-normal">C Bid</th>
              <th className="px-1 py-1 text-right font-normal">C Ask</th>
              <th className="px-1 py-1 text-right font-normal">C IV</th>
              <th className="px-1 py-1 text-right font-normal">C OI</th>
              <th className="px-1 py-1 text-center font-normal text-amber">Strike</th>
              <th className="px-1 py-1 text-left font-normal">P Bid</th>
              <th className="px-1 py-1 text-left font-normal">P Ask</th>
              <th className="px-1 py-1 text-left font-normal">P IV</th>
              <th className="px-1 py-1 text-left font-normal">P OI</th>
            </tr>
          </thead>
          <tbody>
            {options.rows.length ? (
              options.rows.map((row) => (
                <tr key={row.strike} className="border-t border-border">
                  <td className="px-1 py-0.5 text-right">{formatPrice(row.call.bid)}</td>
                  <td className="px-1 py-0.5 text-right">{formatPrice(row.call.ask)}</td>
                  <td className="px-1 py-0.5 text-right">{formatIv(row.call.impliedVolatility)}</td>
                  <td className="px-1 py-0.5 text-right">{formatInt(row.call.openInterest)}</td>
                  <td className="px-1 py-0.5 text-center text-amber">{formatStrike(panel.underlying.kind, row.strike)}</td>
                  <td className="px-1 py-0.5 text-left">{formatPrice(row.put.bid)}</td>
                  <td className="px-1 py-0.5 text-left">{formatPrice(row.put.ask)}</td>
                  <td className="px-1 py-0.5 text-left">{formatIv(row.put.impliedVolatility)}</td>
                  <td className="px-1 py-0.5 text-left">{formatInt(row.put.openInterest)}</td>
                </tr>
              ))
            ) : (
              <tr>
                <td colSpan={9} className="px-2 py-4 text-center text-[11px] text-muted">
                  {options.reason || "Option quotes are blank."}
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </article>
  );
}
