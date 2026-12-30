import { useMemo } from "react";
import { formatIv } from "./format.ts";
import { ivSeries, type IvPoint } from "./ivSeries.ts";
import type { ChainRow } from "./types.ts";

const CALL_COLOR = "#00c853";
const PUT_COLOR = "#ff6d3a";

type ChartLayout = {
  width: number;
  height: number;
  pad: { top: number; right: number; bottom: number; left: number };
  tickFont: number;
  axisFont: number;
  emptyFont: number;
  pointRadius: number;
  strokeWidth: number;
  xTickCount: number;
  yTickCount: number;
  className: string;
};

// The chain graph previously used viewBox height 560 and rendered about 651px
// tall on a 1440-wide window. One third of that height is viewBox height 187.
const CHAIN_LAYOUT: ChartLayout = {
  width: 1200,
  height: 187,
  pad: { top: 16, right: 18, bottom: 34, left: 58 },
  tickFont: 12,
  axisFont: 13,
  emptyFont: 13,
  pointRadius: 3,
  strokeWidth: 1.8,
  xTickCount: 8,
  yTickCount: 4,
  className: "block h-auto w-full",
};

const PANEL_LAYOUT: ChartLayout = {
  width: 1200,
  height: 560,
  pad: { top: 32, right: 32, bottom: 64, left: 84 },
  tickFont: 16,
  axisFont: 18,
  emptyFont: 18,
  pointRadius: 5,
  strokeWidth: 3,
  xTickCount: 8,
  yTickCount: 6,
  className: "block h-[calc(100vh-240px)] min-h-[620px] w-full",
};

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

function AxisLabels({ layout, plotW, plotH }: { layout: ChartLayout; plotW: number; plotH: number }) {
  const axisX = layout.pad.left > 60 ? 26 : 16;
  return (
    <>
      <text x={layout.pad.left + plotW / 2} y={layout.height - 8} textAnchor="middle" fill="#e6e8ee" fontSize={layout.axisFont}>
        Strike
      </text>
      <text
        x={axisX}
        y={layout.pad.top + plotH / 2}
        textAnchor="middle"
        fill="#e6e8ee"
        fontSize={layout.axisFont}
        transform={`rotate(-90 ${axisX} ${layout.pad.top + plotH / 2})`}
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
  const layout = size === "panel" ? PANEL_LAYOUT : CHAIN_LAYOUT;
  const series = useMemo(() => ivSeries(rows), [rows]);
  const points = [...series.calls, ...series.puts];
  const plotW = layout.width - layout.pad.left - layout.pad.right;
  const plotH = layout.height - layout.pad.top - layout.pad.bottom;
  const emptyText = emptyMessage || "IBKR did not publish implied volatility for this expiry. No IV points are plotted.";

  if (!points.length) {
    return (
      <section className="shrink-0 border border-border bg-panel" aria-label="Strike versus implied volatility">
        <ChartFrame expiryLabel={expiryLabel} callCount={0} putCount={0} onEnlarge={onEnlarge} onBack={onBack} />
        <svg viewBox={`0 0 ${layout.width} ${layout.height}`} className={layout.className} role="img" aria-label={`Strike versus IV for ${expiryLabel}`}>
          <rect x={layout.pad.left} y={layout.pad.top} width={plotW} height={plotH} fill="#0b0e14" stroke="#1e222d" />
          <AxisLabels layout={layout} plotW={plotW} plotH={plotH} />
          <text x={layout.pad.left + plotW / 2} y={layout.pad.top + plotH / 2} textAnchor="middle" fill="#c5c9d3" fontSize={layout.emptyFont}>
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
  const xOf = (strike: number) => layout.pad.left + ((strike - xMin) / (xMax - xMin)) * plotW;
  const yOf = (iv: number) => layout.pad.top + (1 - (iv - yMin) / (yMax - yMin)) * plotH;
  const xTicks = strikeTicks(
    points.map((point) => point.strike),
    layout.xTickCount,
  );
  const yTicks = ticks(yMin, yMax, layout.yTickCount);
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
      <svg viewBox={`0 0 ${layout.width} ${layout.height}`} className={layout.className} role="img" aria-label={`Strike versus IV for ${expiryLabel}`}>
        <rect x={layout.pad.left} y={layout.pad.top} width={plotW} height={plotH} fill="#0b0e14" stroke="#1e222d" />
        {yTicks.map((tick) => {
          const y = yOf(tick);
          return (
            <g key={`y-${tick}`}>
              <line x1={layout.pad.left} x2={layout.pad.left + plotW} y1={y} y2={y} stroke="#1e222d" />
              <text x={layout.pad.left - 8} y={y + 4} textAnchor="end" fill="#e6e8ee" fontSize={layout.tickFont}>
                {formatIv(tick)}
              </text>
            </g>
          );
        })}
        {xTicks.map((tick) => {
          const x = xOf(tick);
          return (
            <g key={`x-${tick}`}>
              <line x1={x} x2={x} y1={layout.pad.top} y2={layout.pad.top + plotH} stroke="#1e222d" />
              <text x={x} y={layout.height - 20} textAnchor="middle" fill="#e6e8ee" fontSize={layout.tickFont}>
                {formatStrike(tick)}
              </text>
            </g>
          );
        })}
        {spotX != null ? (
          <g>
            <line x1={spotX} x2={spotX} y1={layout.pad.top} y2={layout.pad.top + plotH} stroke="#ff9900" strokeDasharray="5 4" />
            <text x={spotX + 6} y={layout.pad.top + 14} fill="#ff9900" fontSize={layout.tickFont}>
              Spot
            </text>
          </g>
        ) : null}
        {series.calls.length > 1 ? <path d={pathFor(series.calls, xOf, yOf)} fill="none" stroke={CALL_COLOR} strokeWidth={layout.strokeWidth} /> : null}
        {series.puts.length > 1 ? <path d={pathFor(series.puts, xOf, yOf)} fill="none" stroke={PUT_COLOR} strokeWidth={layout.strokeWidth} /> : null}
        {series.calls.map((point) => (
          <circle key={`c-${point.strike}`} cx={xOf(point.strike)} cy={yOf(point.iv)} r={layout.pointRadius} fill={CALL_COLOR}>
            <title>{`Call ${formatStrike(point.strike)} IV ${formatIv(point.iv)}`}</title>
          </circle>
        ))}
        {series.puts.map((point) => (
          <circle key={`p-${point.strike}`} cx={xOf(point.strike)} cy={yOf(point.iv)} r={layout.pointRadius} fill={PUT_COLOR}>
            <title>{`Put ${formatStrike(point.strike)} IV ${formatIv(point.iv)}`}</title>
          </circle>
        ))}
        <AxisLabels layout={layout} plotW={plotW} plotH={plotH} />
      </svg>
    </section>
  );
}
