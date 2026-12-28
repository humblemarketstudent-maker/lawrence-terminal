import { useCallback, useEffect, useMemo, useRef, useState, type FormEvent } from "react";
import { api } from "./api.ts";
import { formatChange, formatInt, formatIv, formatPct, formatPrice, hktClock, tone } from "./format.ts";
import { IvSmileChart } from "./IvSmileChart.tsx";
import type { Book, BookRow, ChainRow, Desk, OptionSide } from "./types.ts";

const DEFAULT_ID = "HSI";

function SideCells({ side, align }: { side: OptionSide; align: "left" | "right" }) {
  const cls = align === "right" ? "text-right" : "text-left";
  return (
    <>
      <td className={`px-1.5 py-1 ${cls}`}>{formatPrice(side.bid)}</td>
      <td className={`px-1.5 py-1 ${cls}`}>{formatPrice(side.ask)}</td>
      <td className={`px-1.5 py-1 ${cls}`}>{formatPrice(side.last)}</td>
      <td className={`px-1.5 py-1 ${cls}`}>{formatInt(side.volume)}</td>
      <td className={`px-1.5 py-1 ${cls}`}>{formatInt(side.openInterest)}</td>
      <td className={`px-1.5 py-1 ${cls}`}>{formatIv(side.impliedVolatility)}</td>
    </>
  );
}

function nearestStrike(rows: ChainRow[], spot: number | null): number | null {
  if (spot == null || !rows.length) return null;
  return rows.reduce((best, row) => (Math.abs(row.strike - spot) < Math.abs(best - spot) ? row.strike : best), rows[0].strike);
}

function SideTable({
  title,
  rows,
  side,
  atm,
  formatStrike,
  atmRowRef,
  wrapRef,
}: {
  title: string;
  rows: ChainRow[];
  side: "call" | "put";
  atm: number | null;
  formatStrike: (value: number) => string;
  atmRowRef: { current: HTMLTableRowElement | null };
  wrapRef: { current: HTMLDivElement | null };
}) {
  return (
    <section className="flex min-h-0 min-w-0 flex-col border border-border">
      <div className="border-b border-border px-2 py-1 text-[10px] uppercase tracking-[0.14em] text-amber">{title}</div>
      <div ref={wrapRef} className="min-h-0 flex-1 overflow-auto">
        <table className="w-full border-collapse text-[11px]">
          <thead className="sticky top-0 bg-panel text-dim">
            <tr>
              {["Strike", "Bid", "Ask", "Last", "Vol", "OI", "IV"].map((label) => (
                <th key={label} className="px-1 py-1 text-right font-normal first:text-left">{label}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.map((row) => {
              const quote = row[side];
              const mark = atm != null && row.strike === atm;
              return (
                <tr
                  key={`${side}-${row.strike}`}
                  ref={mark ? atmRowRef : undefined}
                  className={`border-t border-border ${mark ? "bg-amber/10" : ""}`}
                >
                  <td className="px-1 py-1 text-left text-amber">{formatStrike(row.strike)}</td>
                  <td className="px-1 py-1 text-right">{formatPrice(quote.bid)}</td>
                  <td className="px-1 py-1 text-right">{formatPrice(quote.ask)}</td>
                  <td className="px-1 py-1 text-right">{formatPrice(quote.last)}</td>
                  <td className="px-1 py-1 text-right">{formatInt(quote.volume)}</td>
                  <td className="px-1 py-1 text-right">{formatInt(quote.openInterest)}</td>
                  <td className="px-1 py-1 text-right">{formatIv(quote.impliedVolatility)}</td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </section>
  );
}

function scrollRowInWrap(wrap: HTMLDivElement | null, row: HTMLTableRowElement | null) {
  if (!wrap || !row) return;
  const wrapRect = wrap.getBoundingClientRect();
  const rowRect = row.getBoundingClientRect();
  wrap.scrollTop += rowRect.top - wrapRect.top - wrap.clientHeight / 2 + row.clientHeight / 2;
}

export default function App() {
  const [book, setBook] = useState<Book | null>(null);
  const [symbol, setSymbol] = useState(DEFAULT_ID);
  const [desk, setDesk] = useState<Desk | null>(null);
  const [expiry, setExpiry] = useState<string>("");
  const [command, setCommand] = useState("HSI");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [clock, setClock] = useState(() => hktClock());
  const [narrow, setNarrow] = useState<"watch" | "desk">("desk");
  const atmRowRef = useRef<HTMLTableRowElement | null>(null);
  const putAtmRowRef = useRef<HTMLTableRowElement | null>(null);
  const tableWrapRef = useRef<HTMLDivElement | null>(null);
  const putWrapRef = useRef<HTMLDivElement | null>(null);
  const scrolledKey = useRef<string>("");
  const loadSeq = useRef(0);
  const [wide, setWide] = useState(() => window.matchMedia("(min-width: 1280px)").matches);

  const loadBook = useCallback(async () => {
    const next = await api.book();
    setBook(next);
  }, []);

  const loadDesk = useCallback(async (nextSymbol: string, nextExpiry?: string) => {
    const seq = ++loadSeq.current;
    setLoading(true);
    setError(null);
    try {
      const payload = await api.desk(nextSymbol, nextExpiry);
      if (seq !== loadSeq.current) return;
      setDesk(payload);
      setSymbol(payload.underlying.id);
      setExpiry(payload.options.expiry?.id ?? "");
      document.title = payload.quote.price != null
        ? `${payload.underlying.display} ${formatPrice(payload.quote.price)} · Option Terminal`
        : "Option Terminal";
    } catch {
      if (seq !== loadSeq.current) return;
      setError("That code is not on the Option Terminal book, or the public feed did not respond.");
    } finally {
      if (seq === loadSeq.current) setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadBook().catch(() => setError("Watchlist quotes did not load."));
    void loadDesk(DEFAULT_ID);
  }, [loadBook, loadDesk]);

  useEffect(() => {
    const timer = window.setInterval(() => setClock(hktClock()), 1000);
    return () => window.clearInterval(timer);
  }, []);

  useEffect(() => {
    const timer = window.setInterval(() => {
      void loadBook().catch(() => undefined);
      void loadDesk(symbol, expiry || undefined);
    }, 30000);
    return () => window.clearInterval(timer);
  }, [expiry, loadBook, loadDesk, symbol]);

  const atm = useMemo(() => nearestStrike(desk?.options.rows ?? [], desk?.quote.price ?? null), [desk]);

  const scrollAtmIntoTable = useCallback(() => {
    scrollRowInWrap(tableWrapRef.current, atmRowRef.current);
    scrollRowInWrap(putWrapRef.current, putAtmRowRef.current);
  }, []);

  useEffect(() => {
    const media = window.matchMedia("(min-width: 1280px)");
    const onChange = () => setWide(media.matches);
    media.addEventListener("change", onChange);
    return () => media.removeEventListener("change", onChange);
  }, []);

  useEffect(() => {
    if (!desk?.options.available || atm == null) return;
    const key = `${desk.underlying.id}:${desk.options.expiry?.id ?? ""}:${wide ? "wide" : "stack"}`;
    if (scrolledKey.current === key) return;
    if (!atmRowRef.current || !tableWrapRef.current) return;
    if (!wide && (!putAtmRowRef.current || !putWrapRef.current)) return;
    scrolledKey.current = key;
    scrollAtmIntoTable();
  }, [atm, desk, scrollAtmIntoTable, wide]);

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    const typed = command.trim();
    if (!typed) return;
    try {
      const hit = await api.resolve(typed);
      setNarrow("desk");
      setCommand(hit.id);
      await loadDesk(hit.id);
    } catch {
      setError("That code is not on the Option Terminal book. Use HSI, HSCEI, HSTECH, 700, 9988, 1810, 3690, or 5.");
    }
  }

  function selectRow(row: BookRow) {
    setNarrow("desk");
    setCommand(row.display);
    void loadDesk(row.id);
  }

  function formatStrike(value: number): string {
    if (desk?.underlying.kind === "index" && Number.isInteger(value)) {
      return value.toLocaleString("en-US");
    }
    return value.toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 3 });
  }

  return (
    <div className="flex h-full min-h-0 flex-col bg-background text-foreground">
      <header className="shrink-0 border-b border-border bg-panel">
        <div className="flex items-center gap-3 px-3 py-2">
          <div className="shrink-0">
            <div className="text-[13px] font-semibold tracking-[0.18em] text-amber">OPTION TERMINAL</div>
            <div className="text-[10px] text-dim">Hong Kong index and stock options</div>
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
                void loadBook();
                void loadDesk(symbol, expiry || undefined);
              }}
            >
              REFRESH
            </button>
          </form>
          <div className="hidden text-right leading-tight md:block">
            <div className="text-[11px]">{clock} HKT</div>
            <div className="text-[10px] text-dim">HKEX DELAYED</div>
          </div>
        </div>
        <div className="flex h-5 items-center px-3 text-[10px] text-dim">
          {error ? <span className="text-down">{error}</span> : <span>Click a name, or type 700 / 9988 / 1810 / 3690 / 5. Mouse use is enough.</span>}
          {loading ? <span className="ml-auto text-amber">LOAD</span> : null}
        </div>
        {loading ? (
          <div className="relative h-px overflow-hidden bg-border">
            <div className="loadbar absolute inset-y-0 w-1/3 bg-amber" />
          </div>
        ) : null}
      </header>

      <div className="flex gap-1 border-b border-border px-2 py-1 xl:hidden">
        <button type="button" className={`px-2 py-1 text-[11px] ${narrow === "watch" ? "text-amber" : "text-muted"}`} onClick={() => setNarrow("watch")}>
          WATCH
        </button>
        <button type="button" className={`px-2 py-1 text-[11px] ${narrow === "desk" ? "text-amber" : "text-muted"}`} onClick={() => setNarrow("desk")}>
          OPTIONS
        </button>
      </div>

      <div className="grid min-h-0 flex-1 xl:grid-cols-[280px_minmax(0,1fr)]">
        <aside className={`min-h-0 overflow-auto border-r border-border bg-panel ${narrow === "watch" ? "block" : "hidden xl:block"}`}>
          <div className="border-b border-border px-2 py-1 text-[10px] uppercase tracking-[0.16em] text-amber">Watch · 8 names</div>
          {(book?.underlyings ?? []).map((row) => {
            const active = row.id === symbol;
            return (
              <button
                key={row.id}
                type="button"
                onClick={() => selectRow(row)}
                className={`grid w-full grid-cols-[minmax(0,1fr)_auto] gap-2 border-b border-border px-2 py-2 text-left ${active ? "bg-amber/10 shadow-[inset_2px_0_0_#ff9900]" : "hover:bg-white/[0.03]"}`}
              >
                <span className="min-w-0">
                  <span className="block truncate text-[12px] text-amber">{row.display}</span>
                  <span className="block truncate text-[10px] text-dim">{row.shortName}</span>
                </span>
                <span className="text-right">
                  <span className="block text-[12px]">{row.quote.status === "unavailable" ? "NO DATA" : formatPrice(row.quote.price)}</span>
                  <span className={`block text-[10px] ${tone(row.quote.change)}`}>{formatPct(row.quote.changePct)}</span>
                </span>
              </button>
            );
          })}
        </aside>

        <main className={`min-h-0 overflow-hidden ${narrow === "desk" ? "flex flex-col" : "hidden xl:flex xl:flex-col"}`}>
          {desk ? (
            <div className="flex h-full min-h-0 flex-col">
              <section className="border-b border-border px-3 py-3">
                <div className="flex flex-wrap items-end gap-4">
                  <div>
                    <div className="text-[11px] text-amber">{desk.underlying.display} · {desk.underlying.ats}</div>
                    <div className="font-sans text-[18px]">{desk.underlying.name}</div>
                  </div>
                  <div className="text-[28px] leading-none">{desk.quote.status === "unavailable" ? "NO DATA" : formatPrice(desk.quote.price)}</div>
                  <div className={tone(desk.quote.change)}>
                    <div>{formatChange(desk.quote.change)}</div>
                    <div className="text-[12px]">{formatPct(desk.quote.changePct)}</div>
                  </div>
                  <div className="grid grid-cols-2 gap-x-4 gap-y-1 text-[11px] text-muted sm:grid-cols-4">
                    <span>O {formatPrice(desk.quote.open)}</span>
                    <span>H {formatPrice(desk.quote.high)}</span>
                    <span>L {formatPrice(desk.quote.low)}</span>
                    <span>P {formatPrice(desk.quote.previousClose)}</span>
                  </div>
                </div>
                <p className="mt-2 text-[11px] text-dim">
                  {desk.quote.source ? `${desk.quote.source} · ` : ""}
                  {desk.quote.asOf ? `${desk.quote.asOf} · ` : ""}
                  {desk.quote.note}
                </p>
              </section>

              <section className="flex min-h-0 flex-1 flex-col p-3">
                <div className="mb-2 flex flex-wrap items-center gap-2">
                  <span className="text-[10px] uppercase tracking-[0.16em] text-amber">OMON · Options</span>
                  {desk.options.expiries.length ? (
                    <label className="flex items-center gap-2 text-[11px] text-muted">
                      <span className="uppercase tracking-[0.14em] text-amber">Expiry</span>
                      <select
                        aria-label="Option expiry"
                        value={expiry}
                        onChange={(event) => {
                          const next = event.target.value;
                          setExpiry(next);
                          void loadDesk(symbol, next);
                        }}
                        className="h-8 min-w-[180px] border border-border bg-background px-2 text-[12px] text-foreground outline-none focus:border-amber"
                      >
                        {desk.options.expiries.map((item) => {
                          const weekly = item.kind === "weekly";
                          const text = weekly
                            ? `${item.label.replace(/\s+W$/i, "")} · Weekly`
                            : `${item.label} · Monthly`;
                          return (
                            <option key={item.id} value={item.id}>
                              {text}
                            </option>
                          );
                        })}
                      </select>
                    </label>
                  ) : null}
                  {desk.options.expiry?.kind === "weekly" ? (
                    <span className="text-[10px] uppercase tracking-[0.14em] text-amber">Weekly</span>
                  ) : null}
                  {desk.options.asOf ? <span className="text-[10px] text-dim">as of {desk.options.asOf}</span> : null}
                  {atm != null ? (
                    <button
                      type="button"
                      className="border border-border px-2 py-1 text-[11px] text-amber"
                      onClick={() => scrollAtmIntoTable()}
                    >
                      NEAR SPOT
                    </button>
                  ) : null}
                </div>

                {!desk.options.available ? (
                  <div className="border border-border bg-panel px-3 py-4 text-[13px] text-muted">
                    {desk.options.reason || "Hong Kong options chain is unavailable."}
                  </div>
                ) : (
                  <div className="flex min-h-0 flex-1 flex-col overflow-hidden">
                    <IvSmileChart
                      rows={desk.options.rows}
                      expiryLabel={desk.options.expiry?.label ?? "Selected expiry"}
                      spot={desk.quote.price}
                      formatStrike={formatStrike}
                    />
                    <div className="min-h-0 flex-1 overflow-hidden">
                    {wide ? (
                      <div ref={tableWrapRef} className="h-full overflow-auto border border-border">
                      <table className="w-full min-w-[860px] border-collapse text-[11px]">
                        <thead className="sticky top-0 bg-panel text-dim">
                          <tr>
                            <th className="px-1.5 py-1 text-right font-normal" colSpan={6}>Calls</th>
                            <th className="px-2 py-1 text-center font-normal text-amber">Strike</th>
                            <th className="px-1.5 py-1 text-left font-normal" colSpan={6}>Puts</th>
                          </tr>
                          <tr>
                            {["Bid", "Ask", "Last", "Vol", "OI", "IV"].map((label) => (
                              <th key={`c-${label}`} className="px-1.5 py-1 text-right font-normal">{label}</th>
                            ))}
                            <th className="px-2 py-1 text-center font-normal text-amber"> </th>
                            {["Bid", "Ask", "Last", "Vol", "OI", "IV"].map((label) => (
                              <th key={`p-${label}`} className="px-1.5 py-1 text-left font-normal">{label}</th>
                            ))}
                          </tr>
                        </thead>
                        <tbody>
                          {desk.options.rows.map((row) => {
                            const mark = atm != null && row.strike === atm;
                            return (
                              <tr
                                key={row.strike}
                                ref={mark ? atmRowRef : undefined}
                                className={`border-t border-border ${mark ? "bg-amber/10" : ""}`}
                              >
                                <SideCells side={row.call} align="right" />
                                <td className="px-2 py-1 text-center text-amber">{formatStrike(row.strike)}</td>
                                <SideCells side={row.put} align="left" />
                              </tr>
                            );
                          })}
                        </tbody>
                      </table>
                      </div>
                    ) : (
                      <div className="grid h-full min-h-0 grid-cols-2 gap-2">
                        <SideTable title="Calls" rows={desk.options.rows} side="call" atm={atm} formatStrike={formatStrike} atmRowRef={atmRowRef} wrapRef={tableWrapRef} />
                        <SideTable title="Puts" rows={desk.options.rows} side="put" atm={atm} formatStrike={formatStrike} atmRowRef={putAtmRowRef} wrapRef={putWrapRef} />
                      </div>
                    )}
                    </div>
                  </div>
                )}
                <p className="mt-2 text-[11px] leading-relaxed text-dim">{desk.options.note}</p>
              </section>
            </div>
          ) : (
            <div className="p-4 text-[12px] text-dim">{loading ? "Loading Option Terminal…" : "Select a name from the watchlist."}</div>
          )}
        </main>
      </div>

      <footer className="flex h-6 shrink-0 items-center gap-3 border-t border-border px-2 text-[10px] text-dim">
        <span className="text-amber">{desk?.underlying.display ?? "—"}</span>
        <span>&lt;OMON&gt;</span>
        <span>{desk?.quote.price != null ? formatPrice(desk.quote.price) : "—"}</span>
        <span>{desk?.options.available ? `${desk.options.rows.length} strikes` : "OPTIONS UNAVAILABLE"}</span>
        <span>{desk?.options.expiry ? desk.options.expiry.label : "—"}</span>
        <span className="ml-auto">Public HKEX delayed data · not a dealing screen</span>
      </footer>
    </div>
  );
}
