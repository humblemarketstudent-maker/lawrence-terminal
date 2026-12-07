import { ALL_FUNCS, EXAMPLES, FUNC_HINT, GLOBAL_FUNCS, MARKET_FUNCS, TICKER_FUNCS } from "./command.ts";
import { deskLabel } from "./label.ts";
import type { SearchHit } from "../types.ts";

export interface Suggestion {
  text: string;
  hint: string;
  name: string;
}

interface NamedSymbol {
  symbol: string;
  name: string;
  label: string;
}

function rank(hit: NamedSymbol, needle: string): number {
  const symbol = hit.symbol.toLowerCase();
  const label = hit.label.toLowerCase();
  const name = hit.name.toLowerCase();
  if (!needle) return 5;
  if (symbol === needle || label === needle) return 0;
  if (symbol.startsWith(needle) || label.startsWith(needle)) return 1;
  if (name.startsWith(needle)) return 2;
  if (symbol.includes(needle) || label.includes(needle)) return 3;
  if (name.includes(needle)) return 4;
  return 9;
}

function requestedFunc(raw: string): string | null {
  const bracket = raw.toUpperCase().match(/<([A-Z]+)>/)?.[1];
  if (bracket && (ALL_FUNCS as readonly string[]).includes(bracket)) return bracket;
  const parts = raw.toUpperCase().split(/\s+/);
  const last = parts[parts.length - 1] ?? "";
  return (ALL_FUNCS as readonly string[]).includes(last) ? last : null;
}

export interface SuggestionList {
  items: Suggestion[];
  matched: boolean;
}

export function buildSuggestions(
  value: string,
  currentSymbol: string,
  watchlist: string[],
  names: Record<string, { name?: string; label?: string }>,
  catalog: SearchHit[],
): SuggestionList {
  const raw = value.trim();
  if (!raw) {
    const examples = [...EXAMPLES.slice(0, 5), "<CMD>", "<CB>", "<COT>", "<ECO>"];
    return {
      matched: false,
      items: examples.map((example) => {
        const code = example.match(/<([A-Z]+)>/)?.[1] ?? "";
        return { text: example, hint: FUNC_HINT[code] ?? "", name: "" };
      }),
    };
  }
  const needle = raw.replace(/<[^>]*>/g, " ").replace(/\s+/g, " ").trim().toLowerCase();
  const pool = new Map<string, NamedSymbol>();
  const add = (symbol: string, name: string, label: string) => {
    const key = symbol.trim();
    if (!key || pool.has(key)) return;
    pool.set(key, { symbol: key, name, label: label || deskLabel(key) });
  };
  for (const symbol of watchlist) {
    const quote = names[symbol];
    add(symbol, quote?.name ?? "", quote?.label ?? deskLabel(symbol));
  }
  for (const hit of catalog) add(hit.symbol, hit.name, hit.label);
  const hits = needle
    ? [...pool.values()]
      .map((hit) => ({ hit, score: rank(hit, needle) }))
      .filter((item) => item.score < 9)
      .sort((a, b) => a.score - b.score || a.hit.symbol.localeCompare(b.hit.symbol))
      .slice(0, 6)
      .map((item) => item.hit)
    : [];
  const focus = hits[0]?.symbol ?? currentSymbol;
  const focusName = hits.find((hit) => hit.symbol === focus)?.name
    ?? names[focus]?.name
    ?? "";
  const wanted = requestedFunc(raw);
  const funcs = wanted && (TICKER_FUNCS as readonly string[]).includes(wanted)
    ? [wanted, ...TICKER_FUNCS.filter((code) => code !== wanted)]
    : [...TICKER_FUNCS];
  const rows: Suggestion[] = funcs.map((code) => ({
    text: `${focus} <${code}>`,
    hint: FUNC_HINT[code] ?? "",
    name: focusName,
  }));
  for (const hit of hits) {
    if (hit.symbol === focus) continue;
    rows.push({
      text: `${hit.symbol} <DES>`,
      hint: FUNC_HINT.DES ?? "",
      name: hit.name,
    });
    if (rows.length >= 8) break;
  }
  const globals = wanted && (GLOBAL_FUNCS as readonly string[]).includes(wanted)
    ? [wanted, ...GLOBAL_FUNCS.filter((code) => code !== wanted)]
    : [...GLOBAL_FUNCS];
  for (const code of globals) {
    rows.push({ text: `<${code}>`, hint: FUNC_HINT[code] ?? "", name: "" });
  }
  const markets = wanted && (MARKET_FUNCS as readonly string[]).includes(wanted)
    ? [wanted, ...MARKET_FUNCS.filter((code) => code !== wanted)]
    : [...MARKET_FUNCS];
  for (const code of markets) {
    rows.push({ text: `<${code}>`, hint: FUNC_HINT[code] ?? "", name: "" });
  }
  const upper = raw.toUpperCase();
  const partial = upper.match(/<([A-Z]*)$/)?.[1];
  const last = upper.split(/\s+/).pop() ?? "";
  const prefix = partial != null
    ? partial
    : ALL_FUNCS.some((code) => last.length > 0 && code.startsWith(last))
      ? last
      : null;
  if (prefix != null) {
    const codes = prefix
      ? ALL_FUNCS.filter((code) => code.startsWith(prefix))
      : [...MARKET_FUNCS, ...GLOBAL_FUNCS];
    const commands: Suggestion[] = codes.map((code) => ({
      text: (TICKER_FUNCS as readonly string[]).includes(code) ? `${focus} <${code}>` : `<${code}>`,
      hint: FUNC_HINT[code] ?? "",
      name: (TICKER_FUNCS as readonly string[]).includes(code) ? focusName : "",
    }));
    rows.unshift(...commands);
  }
  const seen = new Set<string>();
  return {
    matched: hits.length > 0,
    items: rows.filter((row) => {
      if (seen.has(row.text)) return false;
      seen.add(row.text);
      return true;
    }).slice(0, 14),
  };
}
