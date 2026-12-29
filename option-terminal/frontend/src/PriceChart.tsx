import type { Bar } from "./types.ts";
import { formatPrice } from "./format.ts";

const WIDTH = 900;
const HEIGHT = 240;
const PAD = { top: 16, right: 16, bottom: 28, left: 56 };

export function PriceChart({ bars, label }: { bars: Bar[]; label: string }) {
  const closes = bars.map((bar) => bar.close).filter((value): value is number => value != null);
  if (closes.length < 2) {
    return (
      <section className="border border-border bg-panel">
        <div className="border-b border-border px-2 py-1 text-[10px] uppercase tracking-[0.16em] text-amber">Chart</div>
        <div className="px-3 py-6 text-[12px] text-muted">No public chart bars were returned for {label}.</div>
      </section>
    );
  }
  const min = Math.min(...closes);
  const max = Math.max(...closes);
  const span = max - min || 1;
  const plotW = WIDTH - PAD.left - PAD.right;
  const plotH = HEIGHT - PAD.top - PAD.bottom;
  const xOf = (index: number) => PAD.left + (index / (closes.length - 1)) * plotW;
  const yOf = (value: number) => PAD.top + (1 - (value - min) / span) * plotH;
  const path = closes.map((value, index) => `${index === 0 ? "M" : "L"}${xOf(index).toFixed(1)},${yOf(value).toFixed(1)}`).join(" ");

  return (
    <section className="border border-border bg-panel">
      <div className="flex items-center gap-3 border-b border-border px-2 py-1">
        <span className="text-[10px] uppercase tracking-[0.16em] text-amber">Chart</span>
        <span className="text-[11px] text-muted">{label}</span>
        <span className="ml-auto text-[10px] text-dim">Public daily closes, not IBKR live</span>
      </div>
      <svg viewBox={`0 0 ${WIDTH} ${HEIGHT}`} className="block h-[220px] w-full" role="img" aria-label={`${label} chart`}>
        <rect x={PAD.left} y={PAD.top} width={plotW} height={plotH} fill="#0b0e14" stroke="#1e222d" />
        <path d={path} fill="none" stroke="#ff9900" strokeWidth="1.6" />
        <text x={PAD.left - 6} y={PAD.top + 10} textAnchor="end" fill="#8b909c" fontSize="11">
          {formatPrice(max)}
        </text>
        <text x={PAD.left - 6} y={PAD.top + plotH} textAnchor="end" fill="#8b909c" fontSize="11">
          {formatPrice(min)}
        </text>
      </svg>
    </section>
  );
}
