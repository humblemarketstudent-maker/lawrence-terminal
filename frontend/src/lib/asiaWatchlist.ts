/** Cash underlyings for the Hong Kong options on the ASIA watchlist tab. */
export const ASIA_WATCHLIST = [
  "^HSI",
  "^HSCE",
  "HSTECH.HK",
  "0700.HK",
  "9988.HK",
  "1810.HK",
  "3690.HK",
  "0005.HK",
] as const;

export type AsiaWatchSymbol = (typeof ASIA_WATCHLIST)[number];
