/** Yahoo `marketCap` is in the quote currency. Cap sort uses USD so a yen cap does not outrank a dollar cap. */

const AS_MAJOR: Record<string, string> = {
  GBP: "GBP",
  GBX: "GBP",
  ZAC: "ZAR",
  ILA: "ILS",
};

const DIRECT = new Set(["EUR", "GBP", "AUD", "NZD"]);

export const CAP_FX_PAIRS = [
  "EURUSD=X",
  "GBPUSD=X",
  "AUDUSD=X",
  "NZDUSD=X",
  "USDJPY=X",
  "USDHKD=X",
  "USDCNY=X",
  "USDINR=X",
  "USDKRW=X",
  "USDTWD=X",
  "USDCAD=X",
  "USDCHF=X",
  "USDSGD=X",
  "USDTHB=X",
  "USDVND=X",
  "USDBRL=X",
  "USDMXN=X",
  "USDSEK=X",
  "USDDKK=X",
  "USDNOK=X",
  "USDSAR=X",
  "USDAED=X",
  "USDZAR=X",
  "USDILS=X",
  "USDPLN=X",
  "USDKWD=X",
  "USDQAR=X",
];

export function usdMarketCap(
  quote: { marketCap: number | null; currency: string; symbol: string } | undefined,
  fx: Record<string, number>,
): number | null {
  if (!quote || quote.marketCap == null || !Number.isFinite(quote.marketCap)) return null;
  const raw = quote.currency?.trim() ?? "";
  // Chart meta labels London prices GBp (pence). The quote-page marketCap is pounds,
  // and the live quote currency is GBP. Neither figure is divided by 100.
  const major = raw ? (AS_MAJOR[raw.toUpperCase()] ?? raw.toUpperCase()) : quote.symbol.includes(".") ? "" : "USD";
  if (!major) return null;
  if (major === "USD") return quote.marketCap;
  const pair = DIRECT.has(major) ? `${major}USD=X` : `USD${major}=X`;
  const rate = fx[pair];
  if (rate == null || !Number.isFinite(rate) || rate <= 0) return null;
  return DIRECT.has(major) ? quote.marketCap * rate : quote.marketCap / rate;
}
