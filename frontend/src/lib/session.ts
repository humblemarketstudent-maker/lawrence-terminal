/** Cash-session clock for the desk. Hours are the regular local session, not a price. */

export type MarketState = "OPEN" | "PRE" | "POST" | "LUNCH" | "CLOSED" | "—";

interface SessionSpec {
  timeZone: string;
  opens: Array<[number, number]>;
  lunch?: [number, number];
  pre?: [number, number];
  post?: [number, number];
}

const SUFFIX: Record<string, SessionSpec> = {
  HK: { timeZone: "Asia/Hong_Kong", opens: [[9.5, 12], [13, 16]], lunch: [12, 13] },
  T: { timeZone: "Asia/Tokyo", opens: [[9, 11.5], [12.5, 15]], lunch: [11.5, 12.5] },
  L: { timeZone: "Europe/London", opens: [[8, 16.5]] },
  DE: { timeZone: "Europe/Berlin", opens: [[9, 17.5]] },
  F: { timeZone: "Europe/Berlin", opens: [[9, 17.5]] },
  PA: { timeZone: "Europe/Paris", opens: [[9, 17.5]] },
  AS: { timeZone: "Europe/Amsterdam", opens: [[9, 17.5]] },
  BR: { timeZone: "Europe/Brussels", opens: [[9, 17.5]] },
  MI: { timeZone: "Europe/Rome", opens: [[9, 17.5]] },
  MC: { timeZone: "Europe/Madrid", opens: [[9, 17.5]] },
  SW: { timeZone: "Europe/Zurich", opens: [[9, 17.5]] },
  HE: { timeZone: "Europe/Helsinki", opens: [[10, 18.5]] },
  VI: { timeZone: "Europe/Vienna", opens: [[9, 17.5]] },
  CO: { timeZone: "Europe/Copenhagen", opens: [[9, 17]] },
  ST: { timeZone: "Europe/Stockholm", opens: [[9, 17.5]] },
  OL: { timeZone: "Europe/Oslo", opens: [[9, 16.5]] },
  TO: { timeZone: "America/Toronto", opens: [[9.5, 16]] },
  AX: { timeZone: "Australia/Sydney", opens: [[10, 16]] },
  KS: { timeZone: "Asia/Seoul", opens: [[9, 15.5]] },
  KQ: { timeZone: "Asia/Seoul", opens: [[9, 15.5]] },
  TW: { timeZone: "Asia/Taipei", opens: [[9, 13.5]] },
  SS: { timeZone: "Asia/Shanghai", opens: [[9.5, 11.5], [13, 15]], lunch: [11.5, 13] },
  SZ: { timeZone: "Asia/Shanghai", opens: [[9.5, 11.5], [13, 15]], lunch: [11.5, 13] },
  NS: { timeZone: "Asia/Kolkata", opens: [[9.25, 15.5]] },
  BO: { timeZone: "Asia/Kolkata", opens: [[9.25, 15.5]] },
  SR: { timeZone: "Asia/Riyadh", opens: [[10, 15]] },
  SA: { timeZone: "America/Sao_Paulo", opens: [[10, 17]] },
  MX: { timeZone: "America/Mexico_City", opens: [[8.5, 15]] },
  SI: { timeZone: "Asia/Singapore", opens: [[9, 12], [13, 17]], lunch: [12, 13] },
  BK: { timeZone: "Asia/Bangkok", opens: [[10, 12.5], [14, 16.5]], lunch: [12.5, 14] },
  VN: { timeZone: "Asia/Ho_Chi_Minh", opens: [[9, 11.5], [13, 15]], lunch: [11.5, 13] },
  AE: { timeZone: "Asia/Dubai", opens: [[10, 14]] },
};

const US: SessionSpec = {
  timeZone: "America/New_York",
  opens: [[9.5, 16]],
  pre: [4, 9.5],
  post: [16, 20],
};

function clock(now: Date, timeZone: string): { weekday: string; hours: number } | null {
  const parts = new Intl.DateTimeFormat("en-US", {
    timeZone,
    weekday: "short",
    hour: "2-digit",
    minute: "2-digit",
    hourCycle: "h23",
  }).formatToParts(now);
  const weekday = parts.find((part) => part.type === "weekday")?.value;
  const hour = Number(parts.find((part) => part.type === "hour")?.value ?? "NaN");
  const minute = Number(parts.find((part) => part.type === "minute")?.value ?? "NaN");
  if (!weekday || Number.isNaN(hour) || Number.isNaN(minute)) return null;
  return { weekday, hours: (hour === 24 ? 0 : hour) + minute / 60 };
}

function specFor(symbol: string, exchange: string): SessionSpec | null {
  if (symbol.startsWith("^") || symbol.includes("=")) return null;
  const dot = symbol.lastIndexOf(".");
  if (dot >= 0) return SUFFIX[symbol.slice(dot + 1)] ?? null;
  const venue = exchange.toLowerCase();
  if (!venue || /nasdaq|nyse|amex|arca|otc|bats|cboe/.test(venue)) return US;
  return null;
}

function inside(value: number, window: [number, number]): boolean {
  return value >= window[0] && value < window[1];
}

export function marketState(symbol: string, exchange: string, now = new Date()): MarketState {
  const spec = specFor(symbol, exchange);
  if (!spec) return "—";
  const nowClock = clock(now, spec.timeZone);
  if (!nowClock) return "—";
  if (nowClock.weekday === "Sat" || nowClock.weekday === "Sun") return "CLOSED";
  if (spec.opens.some((window) => inside(nowClock.hours, window))) return "OPEN";
  if (spec.lunch && inside(nowClock.hours, spec.lunch)) return "LUNCH";
  if (spec.pre && inside(nowClock.hours, spec.pre)) return "PRE";
  if (spec.post && inside(nowClock.hours, spec.post)) return "POST";
  return "CLOSED";
}

export function hktClock(now = new Date()): string {
  return new Intl.DateTimeFormat("en-GB", {
    timeZone: "Asia/Hong_Kong",
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
    hourCycle: "h23",
  }).format(now);
}
