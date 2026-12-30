import { useMemo } from "react";
import { formatIv } from "./format.ts";
import { ivSeries, type IvPoint } from "./ivSeries.ts";
import type { ChainRow } from "./types.ts";

const CALL_COLOR = "#00c853";
const PUT_COLOR = "#ff6d3a";
const WIDTH = 1200;
const HEIGHT = 560;
const PAD = { top: 32, right: 32, bottom: 64, left: 84 };
const CHAIN_CLASS = "block h-auto min-h-[420px] w-full";
const PANEL_CLASS = "block h-[calc(100vh-240px)] min-h-[620px] w-full";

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

function ChartFrame({
  expiryLabel,
  callCount,
  putCount,
  onEnlarge,
  onBack,
}: {
  expiryLabel: string;
  callCount: number;
  putCount: number;
  onEnlarge?: () => void;
  onBack?: () => void;
}) {
  return (
    <div className="flex flex-wrap items-center gap-3 border-b border-border px-3 py-2">
      <span className="text-[15px] uppercase tracking-[0.14em] text-amber">Strike versus IV</span>
      <span className="text-[13px] text-muted">{expiryLabel}</span>
      <span className="text-[13px] text-dim">IBKR implied volatility for this expiry. Missing IV is left off.</span>
      <span className="ml-auto flex items-center gap-4 text-[13px]">
        <span className="flex items-center gap-1.5 text-up">
          <span className="inline-block h-2.5 w-5 bg-up" /> Calls {callCount}
        </span>
        <span className="flex items-center gap-1.5" style={{ color: PUT_COLOR }}>
          <span className="inline-block h-2.5 w-5" style={{ background: PUT_COLOR }} /> Puts {putCount}
        </span>
        {onEnlarge ? (
          <button type="button" className="h-8 border border-amber px-3 text-[12px] text-amber" onClick={onEnlarge}>
            Enlarge graph
          </button>
        ) : null}
        {onBack ? (
          <button type="button" className="h-8 border border-border px-3 text-[12px] text-amber" onClick={onBack}>
            Back to option chain
          </button>
        ) : null}
      </span>
    </div>
  );
}

function AxisLabels({ plotW, plotH }: { plotW: number; plotH: number }) {
  return (
    <>
      <text x={PAD.left + plotW / 2} y={HEIGHT - 14} textAnchor="middle" fill="#e6e8ee" fontSize="18">
        Strike
      </text>
      <text
        x="26"
        y={PAD.top + plotH / 2}
        textAnchor="middle"
        fill="#e6e8ee"
        fontSize="18"
        transform={`rotate(-90 26 ${PAD.top + plotH / 2})`}
      >
        IV
      </text>
    </>
  );
}

export function IvSmileChart({
  rows,
  expiryLabel,
  spot,
  formatStrike,
  emptyMessage,
  size = "chain",
  onEnlarge,
  onBack,
}: {
  rows: ChainRow[];
  expiryLabel: string;
  spot: number | null;
  formatStrike: (value: number) => string;
  emptyMessage?: string;
  size?: "chain" | "panel";
  onEnlarge?: () => void;
  onBack?: () => void;
}) {
  const series = useMemo(() => ivSeries(rows), [rows]);
  const points = [...series.calls, ...series.puts];
  const plotW = WIDTH - PAD.left - PAD.right;
  const plotH = HEIGHT - PAD.top - PAD.bottom;
  const emptyText = emptyMessage || "IBKR did not publish implied volatility for this expiry. No IV points are plotted.";
  const chartClass = size === "panel" ? PANEL_CLASS : CHAIN_CLASS;

  if (!points.length) {
    return (
      <section className="shrink-0 border border-border bg-panel" aria-label="Strike versus implied volatility">
        <ChartFrame expiryLabel={expiryLabel} callCount={0} putCount={0} onEnlarge={onEnlarge} onBack={onBack} />
        <svg viewBox={`0 0 ${WIDTH} ${HEIGHT}`} className={chartClass} role="img" aria-label={`Strike versus IV for ${expiryLabel}`}>
          <rect x={PAD.left} y={PAD.top} width={plotW} height={plotH} fill="#0b0e14" stroke="#1e222d" />
          <AxisLabels plotW={plotW} plotH={plotH} />
          <text x={PAD.left + plotW / 2} y={PAD.top + plotH / 2} textAnchor="middle" fill="#c5c9d3" fontSize="18">
            {emptyText}
          </text>
        </svg>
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
    8,
  );
  const yTicks = ticks(yMin, yMax, 6);
  const spotX = spot != null && spot >= xMin && spot <= xMax ? xOf(spot) : null;

  return (
    <section className="shrink-0 border border-border bg-panel" aria-label="Strike versus implied volatility">
      <ChartFrame
        expiryLabel={expiryLabel}
        callCount={series.calls.length}
        putCount={series.puts.length}
        onEnlarge={onEnlarge}
        onBack={onBack}
      />
      <svg viewBox={`0 0 ${WIDTH} ${HEIGHT}`} className={chartClass} role="img" aria-label={`Strike versus IV for ${expiryLabel}`}>
        <rect x={PAD.left} y={PAD.top} width={plotW} height={plotH} fill="#0b0e14" stroke="#1e222d" />
        {yTicks.map((tick) => {
          const y = yOf(tick);
          return (
            <g key={`y-${tick}`}>
              <line x1={PAD.left} x2={PAD.left + plotW} y1={y} y2={y} stroke="#1e222d" />
              <text x={PAD.left - 10} y={y + 5} textAnchor="end" fill="#e6e8ee" fontSize="16">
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
              <text x={x} y={HEIGHT - 38} textAnchor="middle" fill="#e6e8ee" fontSize="16">
                {formatStrike(tick)}
              </text>
            </g>
          );
        })}
        {spotX != null ? (
          <g>
            <line x1={spotX} x2={spotX} y1={PAD.top} y2={PAD.top + plotH} stroke="#ff9900" strokeDasharray="5 4" />
            <text x={spotX + 6} y={PAD.top + 18} fill="#ff9900" fontSize="15">
              Spot
            </text>
          </g>
        ) : null}
        {series.calls.length > 1 ? <path d={pathFor(series.calls, xOf, yOf)} fill="none" stroke={CALL_COLOR} strokeWidth="3" /> : null}
        {series.puts.length > 1 ? <path d={pathFor(series.puts, xOf, yOf)} fill="none" stroke={PUT_COLOR} strokeWidth="3" /> : null}
        {series.calls.map((point) => (
          <circle key={`c-${point.strike}`} cx={xOf(point.strike)} cy={yOf(point.iv)} r="5" fill={CALL_COLOR}>
            <title>{`Call ${formatStrike(point.strike)} IV ${formatIv(point.iv)}`}</title>
          </circle>
        ))}
        {series.puts.map((point) => (
          <circle key={`p-${point.strike}`} cx={xOf(point.strike)} cy={yOf(point.iv)} r="5" fill={PUT_COLOR}>
            <title>{`Put ${formatStrike(point.strike)} IV ${formatIv(point.iv)}`}</title>
          </circle>
        ))}
        <AxisLabels plotW={plotW} plotH={plotH} />
      </svg>
    </section>
  );
}
