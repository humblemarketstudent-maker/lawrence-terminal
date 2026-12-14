/** Asia benchmarks on the book. Some do not start with ^ and are not tagged as an index. */
export const ASIA_INDEX_SYMBOLS = [
  "^302000-USD-STRD",
  "^899903-USD-STRD",
  "^899800-USD-STRD",
  "^SPASIA50",
  "^DJAT",
  "^N225",
  "^AXJO",
  "^AORD",
  "^AXKO",
  "^NZ50",
  "000001.SS",
  "399001.SZ",
  "000300.SS",
  "399006.SZ",
  "000688.SS",
  "000905.SS",
  "^HSCE",
  "^HSI",
  "HSTECH.HK",
  "^KS11",
  "^KQ11",
  "^KS200",
  "^TWII",
  "^STI",
  "^JKSE",
  "^SET.BK",
  "^KLSE",
  "PSEI.PS",
  "^VNINDEX.VN",
  "ASEAN40.FGI",
  "^NSEI",
  "^BSESN",
  "^CRSLDX",
] as const;

const ASIA_INDEX = new Set<string>(ASIA_INDEX_SYMBOLS);

export function countsTowardBreadth(symbol: string, assetClass: string | undefined): boolean {
  if (ASIA_INDEX.has(symbol) || symbol.startsWith("^") || assetClass === "index") return false;
  return true;
}
