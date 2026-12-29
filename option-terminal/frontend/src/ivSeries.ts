import type { ChainRow } from "./types.ts";

export type IvPoint = {
  strike: number;
  iv: number;
};

export type IvSeries = {
  calls: IvPoint[];
  puts: IvPoint[];
};

function publishedIv(value: number | null | undefined): number | null {
  if (value == null || Number.isNaN(value)) return null;
  return value;
}

/** Keep only strikes whose IBKR chain already printed an IV. Missing IV is omitted. */
export function ivSeries(rows: ChainRow[]): IvSeries {
  const calls: IvPoint[] = [];
  const puts: IvPoint[] = [];
  for (const row of rows) {
    const callIv = publishedIv(row.call.impliedVolatility);
    const putIv = publishedIv(row.put.impliedVolatility);
    if (callIv != null) calls.push({ strike: row.strike, iv: callIv });
    if (putIv != null) puts.push({ strike: row.strike, iv: putIv });
  }
  calls.sort((a, b) => a.strike - b.strike);
  puts.sort((a, b) => a.strike - b.strike);
  return { calls, puts };
}
