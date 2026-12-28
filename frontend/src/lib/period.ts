import type { Bar } from "../types.ts";

export interface PeriodMove {
  change: number | null;
  changePct: number | null;
  high: number | null;
  low: number | null;
}

export function periodMove(bars: Bar[] | null | undefined): PeriodMove {
  if (!bars || bars.length === 0) {
    return { change: null, changePct: null, high: null, low: null };
  }
  const first = bars[0]?.close;
  const last = bars[bars.length - 1]?.close;
  let high = Number.NEGATIVE_INFINITY;
  let low = Number.POSITIVE_INFINITY;
  for (const bar of bars) {
    if (Number.isFinite(bar.high)) high = Math.max(high, bar.high);
    if (Number.isFinite(bar.low)) low = Math.min(low, bar.low);
  }
  const change = first != null && last != null && Number.isFinite(first) && Number.isFinite(last) ? last - first : null;
  const changePct = change != null && first ? (change / first) * 100 : null;
  return {
    change,
    changePct,
    high: Number.isFinite(high) ? high : null,
    low: Number.isFinite(low) ? low : null,
  };
}
