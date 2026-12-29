import type { Board, Panel } from "./types.ts";

const BOOK = [
  { id: "HSI", display: "HSI", name: "Hang Seng Index", shortName: "HSI", kind: "index" as const, ats: "HSI", conid: 1328298, exchange: "HKFE", ibSymbol: "HSI" },
  { id: "HSCEI", display: "HSCEI", name: "Hang Seng China Enterprises Index", shortName: "HSCEI", kind: "index" as const, ats: "HHI", conid: 26792275, exchange: "HKFE", ibSymbol: "HHI" },
  { id: "HSTECH", display: "HSTECH", name: "Hang Seng TECH Index", shortName: "HSTECH", kind: "index" as const, ats: "HTI", conid: 439670885, exchange: "HKFE", ibSymbol: "HSTECH" },
  { id: "0700.HK", display: "0700.HK", name: "Tencent Holdings", shortName: "Tencent", kind: "stock" as const, ats: "TCH", conid: 152791428, exchange: "SEHK", ibSymbol: "700" },
  { id: "9988.HK", display: "9988.HK", name: "Alibaba Group", shortName: "Alibaba", kind: "stock" as const, ats: "ALB", conid: 391638829, exchange: "SEHK", ibSymbol: "9988" },
  { id: "1810.HK", display: "1810.HK", name: "Xiaomi Corporation", shortName: "Xiaomi", kind: "stock" as const, ats: "MIU", conid: 323608988, exchange: "SEHK", ibSymbol: "1810" },
  { id: "3690.HK", display: "3690.HK", name: "Meituan", shortName: "Meituan", kind: "stock" as const, ats: "MET", conid: 332623976, exchange: "SEHK", ibSymbol: "3690" },
  { id: "0005.HK", display: "0005.HK", name: "HSBC Holdings", shortName: "HSBC", kind: "stock" as const, ats: "HKB", conid: 1616390, exchange: "SEHK", ibSymbol: "5" },
];

const WAITING = "Waiting for IBKR quotes.";
const BLANK = "Trader Workstation is not connected. Option quotes are blank.";

export const BOOK_IDS = BOOK.map((item) => item.id);
export const BOOK_CHOICES = BOOK.map((item) => ({
  id: item.id,
  label: item.kind === "index" ? item.display : `${item.display}  ${item.shortName}`,
}));

export function blankPanelFor(id: string): Panel {
  const item = BOOK.find((row) => row.id === id) ?? BOOK[0];
  return blankPanel(item);
}

function blankPanel(item: (typeof BOOK)[number]): Panel {
  return {
    underlying: item,
    quote: {
      id: item.id,
      display: item.display,
      name: item.name,
      kind: item.kind,
      status: "unavailable",
      price: null,
      bid: null,
      ask: null,
      change: null,
      changePct: null,
      previousClose: null,
      open: null,
      high: null,
      low: null,
      volume: null,
      currency: "HKD",
      asOf: null,
      source: null,
      note: WAITING,
      conid: item.conid,
      marketDataStatus: null,
    },
    options: {
      available: false,
      reason: WAITING,
      expiries: [],
      expiry: null,
      rows: [],
      asOf: null,
      source: null,
      delayed: false,
      atmHint: null,
      note: WAITING,
    },
    asOf: "",
  };
}

export function disconnectedBoard(): Board {
  const base = blankBoard();
  return {
    ...base,
    ibkr: {
      ...base.ibkr,
      detail: BLANK,
    },
    panels: base.panels.map((panel) => ({
      ...panel,
      quote: { ...panel.quote, note: BLANK },
      options: { ...panel.options, reason: BLANK, note: BLANK },
    })),
  };
}

export function blankBoard(): Board {
  return {
    name: "Option Terminal",
    ibkr: {
      connected: false,
      transport: "tws",
      host: "127.0.0.1",
      port: 7497,
      label: "TWS paper 127.0.0.1:7497",
      detail: "Checking IBKR…",
      marketDataStatus: null,
    },
    panels: BOOK.map(blankPanel),
    asOf: "",
  };
}
