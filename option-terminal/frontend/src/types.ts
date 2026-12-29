export type Quote = {
  id: string;
  display: string;
  name: string;
  kind: "index" | "stock";
  status: "ok" | "unavailable";
  price: number | null;
  bid?: number | null;
  ask?: number | null;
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
  conid?: number;
  conidVerified?: boolean;
  availability?: string | null;
  marketDataStatus?: string | null;
};

export type IbkrStatus = {
  connected: boolean;
  authenticated?: boolean;
  transport: string;
  host: string;
  port: number;
  scheme?: string | null;
  label: string;
  clientId?: number;
  detail: string;
  marketDataStatus?: string | null;
};

export type IbkrConfig = {
  transport: string;
  host: string;
  port: number;
  clientId: number;
  scheme: string;
  label: string;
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
  source: string | null;
  delayed: boolean;
  atmHint: number | null;
  note: string;
};

export type Panel = {
  underlying: {
    id: string;
    display: string;
    name: string;
    shortName: string;
    kind: "index" | "stock";
    ats: string;
    conid: number;
    exchange: string;
    ibSymbol: string;
  };
  quote: Quote;
  options: OptionsBoard;
  asOf: string;
};

export type Board = {
  name: string;
  ibkr: IbkrStatus;
  panels: Panel[];
  asOf: string;
};

export type PanelResponse = Panel & { ibkr?: IbkrStatus };

export type Bar = {
  time: string;
  open: number | null;
  high: number | null;
  low: number | null;
  close: number | null;
  volume: number | null;
};

export type UnderlyingView = {
  underlying: {
    id: string;
    display: string;
    name: string;
    shortName: string;
    kind: "index" | "stock";
    conid: number;
    exchange: string;
  };
  ibkr: IbkrStatus;
  quote: Quote;
  chart: {
    bars: Bar[];
    meta: {
      symbol?: string;
      name?: string | null;
      exchange?: string | null;
      currency?: string | null;
    };
    source: string;
    available: boolean;
    note: string;
  };
  news: { title: string; link: string | null; published: string | null; source: string }[];
  info: {
    name: string;
    display: string;
    kind: string;
    exchange: string | null;
    currency: string | null;
    ibConid: number;
    ibSymbol: string;
    ibExchange: string;
    sector: string | null;
    industry: string | null;
    website: string | null;
    summary: string | null;
    employees: number | null;
    country: string | null;
  };
  recentTrading: {
    bars: Bar[];
    source: string | null;
    note: string;
  };
  fundamentals: {
    available: boolean;
    reason: string | null;
    fields: Record<string, number | string | null>;
    source: string | null;
    note?: string;
  };
  shortSell: {
    applicable: boolean;
    note: string;
    shortShareOfTurnoverPct: number | null;
    cashTurnover: { turnover: number | null; volume: number | null; source: string; asOf?: string | null } | null;
    hkex: {
      tradingDate: string | null;
      session: string | null;
      shares: number | null;
      turnover: number | null;
      name: string | null;
      source: string;
      available: boolean;
    } | null;
    sfc: {
      reportDate: string | null;
      shares: number | null;
      valueHkd: number | null;
      source: string;
      available: boolean;
      history: { date: string | null; shares: number | null; valueHkd: number | null }[];
    } | null;
  };
  asOf: string;
};
