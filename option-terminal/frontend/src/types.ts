export type Quote = {
  id: string;
  display: string;
  name: string;
  kind: "index" | "stock";
  status: "ok" | "unavailable";
  price: number | null;
  change: number | null;
  changePct: number | null;
  previousClose: number | null;
  open: number | null;
  high: number | null;
  low: number | null;
  volume: number | null;
  currency: string;
  asOf: string | null;
  source: string | null;
  note: string;
};

export type BookRow = {
  id: string;
  display: string;
  name: string;
  shortName: string;
  kind: "index" | "stock";
  ats: string;
  quote: Quote;
};

export type Book = {
  name: string;
  underlyings: BookRow[];
  asOf: string;
};

export type OptionSide = {
  bid: number | null;
  ask: number | null;
  last: number | null;
  volume: number | null;
  openInterest: number | null;
  impliedVolatility: number | null;
};

export type ChainRow = {
  strike: number;
  call: OptionSide;
  put: OptionSide;
};

export type Expiry = {
  id: string;
  label: string;
  kind?: "monthly" | "weekly";
};

export type OptionsBoard = {
  available: boolean;
  reason: string | null;
  expiries: Expiry[];
  expiry: Expiry | null;
  rows: ChainRow[];
  asOf: string | null;
  source: string;
  delayed: boolean;
  atmHint: number | null;
  note: string;
};

export type Desk = {
  underlying: {
    id: string;
    display: string;
    name: string;
    shortName: string;
    kind: "index" | "stock";
    ats: string;
  };
  quote: Quote;
  options: OptionsBoard;
  asOf: string;
};
