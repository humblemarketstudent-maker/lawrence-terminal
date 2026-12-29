import { PriceChart } from "./PriceChart.tsx";
import { dataFreshnessLabel, formatInt, formatPct, formatPrice } from "./format.ts";
import type { UnderlyingView as View } from "./types.ts";

function day(value: string | null | undefined): string {
  if (!value) return "—";
  return value.slice(0, 10);
}

function field(value: number | string | null | undefined, kind: "price" | "int" | "pct" | "text" = "text"): string {
  if (value == null || value === "") return "—";
  if (kind === "text") return String(value);
  if (typeof value !== "number") return String(value);
  if (kind === "int") return formatInt(value);
  if (kind === "pct") return formatPct(value > 0 && value <= 1 ? value * 100 : value);
  return formatPrice(value);
}

export function UnderlyingView({ view, onBack }: { view: View; onBack: () => void }) {
  const funds = view.fundamentals.fields || {};
  const freshness = dataFreshnessLabel(view.ibkr.connected, view.quote.marketDataStatus || view.ibkr.marketDataStatus);
  const live = freshness === "LIVE";
  return (
    <div className="flex h-full min-h-0 flex-col overflow-auto p-3">
      <div className="mb-3 flex flex-wrap items-end gap-3">
        <button type="button" onClick={onBack} className="h-8 border border-border px-3 text-[12px] text-amber">
          BACK TO PANELS
        </button>
        <div>
          <div className="text-[11px] text-amber">
            {view.underlying.display} · {view.underlying.exchange} {view.underlying.conid}
          </div>
          <div className="font-sans text-[20px]">{view.underlying.name}</div>
        </div>
        <div className="text-[24px] leading-none">{view.quote.price == null ? "—" : formatPrice(view.quote.price)}</div>
        <div className="text-[11px] text-dim">{view.quote.note}</div>
      </div>

      <div className={`mb-3 border px-3 py-2 text-[13px] font-semibold ${live ? "border-up/40 bg-up/10 text-up" : "border-down/40 bg-down/10 text-down"}`}>
        {!view.ibkr.connected
          ? "NOT CONNECTED. Trader Workstation is not connected. Option quotes are blank."
          : freshness === "LIVE"
            ? "LIVE. IBKR reports REALTIME market data."
            : freshness === "DELAYED"
              ? "DELAYED. These are IBKR delayed quotes, not live."
              : freshness === "FROZEN"
                ? "FROZEN. These IBKR quotes are not live."
                : "Trader Workstation is connected. Waiting for IBKR market-data status."}
      </div>

      {!view.ibkr.connected ? (
        <div className="mb-3 border border-down/40 bg-down/10 px-3 py-2 text-[12px] text-down">
          {view.underlying.kind === "stock"
            ? "Chart, news, fundamentals, and short-sell reports below are public sources, not option quotes."
            : "Chart, news, and info below are public sources, not option quotes."}
        </div>
      ) : null}

      <div className="grid gap-3 xl:grid-cols-[minmax(0,1.4fr)_minmax(280px,0.8fr)]">
        <PriceChart bars={view.chart.bars} label={view.underlying.display} />
        <section className="border border-border bg-panel">
          <div className="border-b border-border px-2 py-1 text-[10px] uppercase tracking-[0.16em] text-amber">Info</div>
          <dl className="grid grid-cols-[110px_minmax(0,1fr)] gap-x-2 gap-y-1 px-3 py-2 text-[12px]">
            <dt className="text-dim">Name</dt>
            <dd>{view.info.name}</dd>
            <dt className="text-dim">Exchange</dt>
            <dd>{view.info.exchange || "—"}</dd>
            <dt className="text-dim">Currency</dt>
            <dd>{view.info.currency || "—"}</dd>
            <dt className="text-dim">IBKR conid</dt>
            <dd>{view.info.ibConid}</dd>
            <dt className="text-dim">IBKR symbol</dt>
            <dd>
              {view.info.ibSymbol} · {view.info.ibExchange}
            </dd>
            <dt className="text-dim">Sector</dt>
            <dd>{view.info.sector || "—"}</dd>
            <dt className="text-dim">Industry</dt>
            <dd>{view.info.industry || "—"}</dd>
            <dt className="text-dim">Country</dt>
            <dd>{view.info.country || "—"}</dd>
          </dl>
          {view.info.summary ? <p className="border-t border-border px-3 py-2 text-[11px] leading-relaxed text-muted">{view.info.summary}</p> : null}
        </section>
      </div>

      <div className="mt-3 grid gap-3 xl:grid-cols-2">
        <section className="border border-border bg-panel">
          <div className="border-b border-border px-2 py-1 text-[10px] uppercase tracking-[0.16em] text-amber">News</div>
          <ul className="divide-y divide-border">
            {view.news.length ? (
              view.news.map((item) => (
                <li key={`${item.title}-${item.published}`} className="px-3 py-2">
                  {item.link ? (
                    <a href={item.link} target="_blank" rel="noreferrer" className="text-[12px] text-foreground hover:text-amber">
                      {item.title}
                    </a>
                  ) : (
                    <div className="text-[12px]">{item.title}</div>
                  )}
                  <div className="text-[10px] text-dim">
                    {item.source}
                    {item.published ? ` · ${day(item.published)}` : ""}
                  </div>
                </li>
              ))
            ) : (
              <li className="px-3 py-3 text-[12px] text-muted">No public headlines were returned.</li>
            )}
          </ul>
        </section>

        <section className="border border-border bg-panel">
          <div className="border-b border-border px-2 py-1 text-[10px] uppercase tracking-[0.16em] text-amber">Recent trading</div>
          <p className="px-3 pt-2 text-[10px] text-dim">{view.recentTrading.note}</p>
          <table className="mt-1 w-full border-collapse text-[11px]">
            <thead className="text-dim">
              <tr>
                {["Date", "Open", "High", "Low", "Close", "Volume"].map((label) => (
                  <th key={label} className="px-2 py-1 text-right font-normal first:text-left">
                    {label}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {view.recentTrading.bars.length ? (
                view.recentTrading.bars.map((bar) => (
                  <tr key={bar.time} className="border-t border-border">
                    <td className="px-2 py-1 text-left">{day(bar.time)}</td>
                    <td className="px-2 py-1 text-right">{formatPrice(bar.open)}</td>
                    <td className="px-2 py-1 text-right">{formatPrice(bar.high)}</td>
                    <td className="px-2 py-1 text-right">{formatPrice(bar.low)}</td>
                    <td className="px-2 py-1 text-right">{formatPrice(bar.close)}</td>
                    <td className="px-2 py-1 text-right">{formatInt(bar.volume)}</td>
                  </tr>
                ))
              ) : (
                <tr>
                  <td colSpan={6} className="px-3 py-3 text-muted">
                    No public daily bars were returned.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </section>
      </div>

      {view.underlying.kind === "stock" ? (
        <div className="mt-3 grid gap-3 xl:grid-cols-2">
          <section className="border border-border bg-panel">
            <div className="border-b border-border px-2 py-1 text-[10px] uppercase tracking-[0.16em] text-amber">Stock fundamentals</div>
            {view.fundamentals.available ? (
              <dl className="grid grid-cols-2 gap-x-4 gap-y-1 px-3 py-2 text-[12px]">
                <div>Market cap {field(funds.marketCap, "int")}</div>
                <div>P/E {field(funds.trailingPE, "price")}</div>
                <div>Forward P/E {field(funds.forwardPE, "price")}</div>
                <div>EPS {field(funds.eps, "price")}</div>
                <div>Dividend yield {field(funds.dividendYield, "pct")}</div>
                <div>Beta {field(funds.beta, "price")}</div>
                <div>Shares {field(funds.sharesOutstanding, "int")}</div>
                <div>Revenue {field(funds.revenue, "int")}</div>
                <div>52w high {field(funds.fiftyTwoWeekHigh, "price")}</div>
                <div>52w low {field(funds.fiftyTwoWeekLow, "price")}</div>
                <div>Profit margin {field(funds.profitMargins, "pct")}</div>
                <div>Target {field(funds.targetMeanPrice, "price")}</div>
              </dl>
            ) : (
              <p className="px-3 py-3 text-[12px] text-muted">{view.fundamentals.reason || "Fundamentals unavailable."}</p>
            )}
            <p className="border-t border-border px-3 py-2 text-[10px] text-dim">{view.fundamentals.note || view.fundamentals.source}</p>
          </section>

          <section className="border border-border bg-panel">
            <div className="border-b border-border px-2 py-1 text-[10px] uppercase tracking-[0.16em] text-amber">Short sell</div>
            <div className="space-y-2 px-3 py-2 text-[12px]">
              <div>
                <div className="text-[10px] uppercase tracking-[0.12em] text-dim">HKEX daily short-selling turnover</div>
                <div>Date {view.shortSell.hkex?.tradingDate || "—"} · {view.shortSell.hkex?.session || "—"}</div>
                <div>Shares {formatInt(view.shortSell.hkex?.shares)}</div>
                <div>Turnover {formatInt(view.shortSell.hkex?.turnover)}</div>
              </div>
              <div>
                <div className="text-[10px] uppercase tracking-[0.12em] text-dim">HKEX daily cash turnover</div>
                <div>Turnover {formatInt(view.shortSell.cashTurnover?.turnover)}</div>
                <div>Volume {formatInt(view.shortSell.cashTurnover?.volume)}</div>
                <div>As of {view.shortSell.cashTurnover?.asOf || "—"}</div>
                <div>Short share of turnover {formatPct(view.shortSell.shortShareOfTurnoverPct)}</div>
              </div>
              <div>
                <div className="text-[10px] uppercase tracking-[0.12em] text-dim">SFC weekly aggregated short positions</div>
                <div>Report date {view.shortSell.sfc?.reportDate || "—"}</div>
                <div>Shares {formatInt(view.shortSell.sfc?.shares)}</div>
                <div>Value {formatInt(view.shortSell.sfc?.valueHkd)}</div>
                <table className="mt-1 w-full border-collapse text-[11px]">
                  <thead className="text-dim">
                    <tr>
                      <th className="py-1 text-left font-normal">Date</th>
                      <th className="py-1 text-right font-normal">Shares</th>
                      <th className="py-1 text-right font-normal">HK$</th>
                    </tr>
                  </thead>
                  <tbody>
                    {(view.shortSell.sfc?.history ?? []).map((row) => (
                      <tr key={`${row.date}-${row.shares}`} className="border-t border-border">
                        <td className="py-1">{row.date || "—"}</td>
                        <td className="py-1 text-right">{formatInt(row.shares)}</td>
                        <td className="py-1 text-right">{formatInt(row.valueHkd)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              <p className="text-[10px] text-dim">{view.shortSell.note}</p>
            </div>
          </section>
        </div>
      ) : (
        <p className="mt-3 text-[11px] text-dim">{view.shortSell.note}</p>
      )}
    </div>
  );
}
