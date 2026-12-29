import { useMemo } from "react";
import { formatIv } from "./format.ts";
import { ivSeries, type IvPoint } from "./ivSeries.ts";
import type { ChainRow } from "./types.ts";

const CALL_COLOR = "#00c853";
const PUT_COLOR = "#ff6d3a";
const WIDTH = 1000;
const HEIGHT = 236;
const PAD = { top: 18, right: 18, bottom: 36, left: 48 };

function extent(values: number[], fallbackMin: number, fallbackMax: number): [number, number] {
  if (!values.length) return [fallbackMin, fallbackMax];
  let min = values[0];
  let max = values[0];
  for (const value of values) {
    if (value < min) min = value;
    if (value > max) max = value;
  }
  if (min === max) {
    const pad = Math.abs(min) * 0.05 || 1;
    return [min - pad, max + pad];
  }
  const pad = (max - min) * 0.06;
  return [min - pad, max + pad];
}

function ticks(min: number, max: number, count: number): number[] {
  if (count < 2) return [min, max];
  const step = (max - min) / (count - 1);
  return Array.from({ length: count }, (_, index) => min + step * index);
}

function strikeTicks(strikes: number[], count: number): number[] {
  const unique = [...new Set(strikes)].sort((a, b) => a - b);
  if (unique.length <= count) return unique;
  const last = unique.length - 1;
  const picked = new Set<number>();
  for (let i = 0; i < count; i += 1) {
    picked.add(unique[Math.round((i * last) / (count - 1))]);
  }
  return [...picked];
}

function pathFor(points: IvPoint[], xOf: (strike: number) => number, yOf: (iv: number) => number): string {
  return points.map((point, index) => `${index === 0 ? "M" : "L"}${xOf(point.strike).toFixed(2)},${yOf(point.iv).toFixed(2)}`).join(" ");
}

export function IvSmileChart({
  rows,
  expiryLabel,
  spot,
  formatStrike,
  emptyMessage,
  compact = false,
}: {
  rows: ChainRow[];
  expiryLabel: string;
  spot: number | null;
  formatStrike: (value: number) => string;
  emptyMessage?: string;
  compact?: boolean;
}) {
  const series = useMemo(() => ivSeries(rows), [rows]);
  const points = [...series.calls, ...series.puts];
  const plotW = WIDTH - PAD.left - PAD.right;
  const plotH = HEIGHT - PAD.top - PAD.bottom;

  if (!points.length) {
    return (
      <section className="mb-2 shrink-0 border border-border bg-panel" aria-label="Strike versus implied volatility">
        <div className="flex flex-wrap items-center gap-3 border-b border-border px-2 py-1">
          <span className="text-[10px] uppercase tracking-[0.16em] text-amber">Strike · IV</span>
          <span className="text-[11px] text-muted">{expiryLabel}</span>
        </div>
        <div className={`px-3 text-[12px] text-muted ${compact ? "py-3" : "py-6"}`}>
          {emptyMessage || "IBKR did not publish implied volatility for this expiry. No IV points are plotted."}
        </div>
      </section>
    );
  }

  const [xMin, xMax] = extent(
    points.map((point) => point.strike),
    0,
    1,
  );
  const [yMinRaw, yMaxRaw] = extent(
    points.map((point) => point.iv),
    0,
    1,
  );
  const yMin = Math.max(0, yMinRaw);
  const yMax = yMaxRaw;
  const xOf = (strike: number) => PAD.left + ((strike - xMin) / (xMax - xMin)) * plotW;
  const yOf = (iv: number) => PAD.top + (1 - (iv - yMin) / (yMax - yMin)) * plotH;
  const xTicks = strikeTicks(
    points.map((point) => point.strike),
    6,
  );
  const yTicks = ticks(yMin, yMax, 5);
  const spotX = spot != null && spot >= xMin && spot <= xMax ? xOf(spot) : null;

  return (
    <section className="mb-2 shrink-0 border border-border bg-panel" aria-label="Strike versus implied volatility">
      <div className="flex flex-wrap items-center gap-3 border-b border-border px-2 py-1">
        <span className="text-[10px] uppercase tracking-[0.16em] text-amber">Strike · IV</span>
        <span className="text-[11px] text-muted">{expiryLabel}</span>
        <span className="text-[10px] text-dim">IBKR IV · missing IV omitted</span>
        <span className="ml-auto flex items-center gap-3 text-[10px]">
          <span className="flex items-center gap-1 text-up">
            <span className="inline-block h-1.5 w-3 bg-up" /> Calls {series.calls.length}
          </span>
          <span className="flex items-center gap-1" style={{ color: PUT_COLOR }}>
            <span className="inline-block h-1.5 w-3" style={{ background: PUT_COLOR }} /> Puts {series.puts.length}
          </span>
        </span>
      </div>
      <svg viewBox={`0 0 ${WIDTH} ${HEIGHT}`} className={`block w-full ${compact ? "h-[92px]" : "h-[220px]"}`} role="img" aria-label={`Strike versus IV for ${expiryLabel}`}>
        <rect x={PAD.left} y={PAD.top} width={plotW} height={plotH} fill="#0b0e14" stroke="#1e222d" />
        {yTicks.map((tick) => {
          const y = yOf(tick);
          return (
            <g key={`y-${tick}`}>
              <line x1={PAD.left} x2={PAD.left + plotW} y1={y} y2={y} stroke="#1e222d" />
              <text x={PAD.left - 6} y={y + 3} textAnchor="end" fill="#8b909c" fontSize="11">
                {formatIv(tick)}
              </text>
            </g>
          );
        })}
        {xTicks.map((tick) => {
          const x = xOf(tick);
          return (
            <g key={`x-${tick}`}>
              <line x1={x} x2={x} y1={PAD.top} y2={PAD.top + plotH} stroke="#1e222d" />
              <text x={x} y={HEIGHT - 12} textAnchor="middle" fill="#8b909c" fontSize="11">
                {formatStrike(tick)}
              </text>
            </g>
          );
        })}
        {spotX != null ? (
          <g>
            <line x1={spotX} x2={spotX} y1={PAD.top} y2={PAD.top + plotH} stroke="#ff9900" strokeDasharray="4 3" />
            <text x={spotX + 4} y={PAD.top + 12} fill="#ff9900" fontSize="10">
              Spot
            </text>
          </g>
        ) : null}
        {series.calls.length > 1 ? <path d={pathFor(series.calls, xOf, yOf)} fill="none" stroke={CALL_COLOR} strokeWidth="1.6" /> : null}
        {series.puts.length > 1 ? <path d={pathFor(series.puts, xOf, yOf)} fill="none" stroke={PUT_COLOR} strokeWidth="1.6" /> : null}
        {series.calls.map((point) => (
          <circle key={`c-${point.strike}`} cx={xOf(point.strike)} cy={yOf(point.iv)} r="2.4" fill={CALL_COLOR}>
            <title>{`Call ${formatStrike(point.strike)} IV ${formatIv(point.iv)}`}</title>
          </circle>
        ))}
        {series.puts.map((point) => (
          <circle key={`p-${point.strike}`} cx={xOf(point.strike)} cy={yOf(point.iv)} r="2.4" fill={PUT_COLOR}>
            <title>{`Put ${formatStrike(point.strike)} IV ${formatIv(point.iv)}`}</title>
          </circle>
        ))}
        <text x={PAD.left + plotW / 2} y={HEIGHT - 1} textAnchor="middle" fill="#5c6370" fontSize="10">
          Strike
        </text>
        <text x="12" y={PAD.top + plotH / 2} textAnchor="middle" fill="#5c6370" fontSize="10" transform={`rotate(-90 12 ${PAD.top + plotH / 2})`}>
          IV
        </text>
      </svg>
    </section>
  );
}
