import type { FuncCode, MarketCode } from "../types.ts";

export const TICKER_FUNCS = ["DES", "GP", "FA", "N", "DVD", "EE", "ANR", "OMON"] as const;
export const GLOBAL_FUNCS = ["ECO", "WMI", "BRIEF"] as const;
export const MARKET_FUNCS = ["CB", "COT"] as const;
export const ALL_FUNCS = [...TICKER_FUNCS, ...GLOBAL_FUNCS, ...MARKET_FUNCS] as const;

const FUNC_SET = new Set<string>(ALL_FUNCS);

/** Recents store a ticker only. Drop leading or trailing function codes such as DES or N. */
export function recentTicker(raw: string): string {
  const stripped = raw
    .trim()
    .toUpperCase()
    .replace(/<([A-Z]+)>/g, (token, code: string) => (FUNC_SET.has(code) ? " " : token))
    .replace(/\s+/g, " ")
    .trim();
  if (!stripped) return "";
  const parts = stripped.split(" ");
  while (parts.length > 1 && FUNC_SET.has(parts[0] ?? "")) parts.shift();
  while (parts.length > 1 && FUNC_SET.has(parts[parts.length - 1] ?? "")) parts.pop();
  return parts.join(" ");
}

export interface ParsedCommand {
  func: FuncCode | "BRIEF" | MarketCode;
  symbol: string | null;
}

export function parseCommand(input: string): ParsedCommand | { error: string } {
  const raw = input.trim();
  if (!raw) return { error: "Enter a ticker or command. Try AAPL or AAPL US <DES>." };
  const upper = raw.toUpperCase();
  let func: string | null = null;
  let rest = upper;
  const bracket = upper.match(/<([A-Z]+)>/);
  if (bracket) {
    func = bracket[1];
    rest = upper.replace(bracket[0], " ").replace(/\s+/g, " ").trim();
  } else {
    const parts = upper.split(/\s+/);
    const last = parts[parts.length - 1];
    if ((ALL_FUNCS as readonly string[]).includes(last)) {
      func = last;
      rest = parts.slice(0, -1).join(" ");
    }
  }
  if (!func) {
    return { func: "DES", symbol: rest };
  }
  if (!(ALL_FUNCS as readonly string[]).includes(func)) {
    return { error: "Unknown function. Use DES, GP, FA, N, DVD, EE, ANR, OMON, ECO, WMI, BRIEF, CB, or COT." };
  }
  if ((MARKET_FUNCS as readonly string[]).includes(func)) {
    return { func: func as MarketCode, symbol: null };
  }
  if (!rest) {
    if ((GLOBAL_FUNCS as readonly string[]).includes(func) || func === "N") {
      return { func: func as ParsedCommand["func"], symbol: null };
    }
    return { error: `<${func}> needs a ticker. Example: AAPL or AAPL US <${func}>.` };
  }
  return { func: func as ParsedCommand["func"], symbol: rest };
}

export const EXAMPLES = [
  "AAPL US <DES>",
  "AAPL US <GP>",
  "AAPL US <FA>",
  "AAPL US <N>",
  "AAPL US <DVD>",
  "AAPL US <EE>",
  "AAPL US <ANR>",
  "AAPL US <OMON>",
  "700 <OMON>",
  "<WMI>",
  "NVDA US <GP>",
  "0700 HK <DES>",
  "MSFT US <FA>",
  "<ECO>",
  "<BRIEF>",
  "<CB>",
  "<COT>",
];

export const FUNC_HINT: Record<string, string> = {
  DES: "Company tear sheet",
  GP: "Price & volume chart",
  FA: "Financial statements",
  N: "News wire",
  DVD: "Dividends",
  EE: "Earnings estimates",
  ANR: "Analyst recommendations",
  OMON: "Options chain",
  ECO: "Economic calendar",
  WMI: "World index monitor",
  BRIEF: "Morning note",
  CB: "Central bank policy",
  COT: "CFTC positioning",
};
