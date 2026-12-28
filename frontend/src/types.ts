export type SourceKind = "live" | "cache" | "fixture";

export interface Meta {
  source: SourceKind;
  provider: string;
  asOf: string;
  stale: boolean;
  warning?: string | null;
}

export interface Section<T> {
  data: T;
  meta: Meta;
}

export interface Quote {
  symbol: string;
  name: string;
  label: string;
  assetClass: string;
  currency: string;
  exchange: string;
  price: number | null;
  change: number | null;
  changePct: number | null;
  open: number | null;
  high: number | null;
  low: number | null;
  previousClose: number | null;
  volume: number | null;
  avgVolume30d: number | null;
  volumeRatio: number | null;
  week52High: number | null;
  week52Low: number | null;
  marketCap: number | null;
  sparkline: number[];
  status: "ok" | "unavailable";
  sample: boolean;
  asOf: string;
}

export interface Bar {
  time: number | string;
  open: number;
  high: number;
  low: number;
  close: number;
  volume: number;
}

export interface History {
  symbol: string;
  range: string;
  interval: string;
  bars: Bar[];
  sample: boolean;
}

export interface Executive {
  name: string;
  title: string;
}

export interface Multiple {
  key: string;
  label: string;
  value: number | null;
  unit: string;
}

export interface PeerRow {
  symbol: string;
  name: string;
  label: string;
  marketCap: number | null;
  trailingPE: number | null;
  forwardPE: number | null;
  evEbitda: number | null;
  priceBook: number | null;
  revenueGrowth: number | null;
  ytd: number | null;
  price: number | null;
  change: number | null;
  changePct: number | null;
  currency: string | null;
  status: "ok" | "unavailable";
}

export interface CompanyEvent {
  kind: "earnings" | "ex-dividend" | "dividend";
  label: string;
  date: string;
  detail: string | null;
}

export interface AnalystView {
  recommendation: string | null;
  targetLow: number | null;
  targetMean: number | null;
  targetHigh: number | null;
  numAnalysts: number | null;
}

export interface OptionSnapshot {
  expiry: string;
  underlying: number | null;
  atmStrike: number | null;
  callLast: number | null;
  putLast: number | null;
  callIV: number | null;
  putIV: number | null;
  callOI: number | null;
  putOI: number | null;
  sample: boolean;
}

export interface CompanyProfile {
  symbol: string;
  name: string;
  label: string;
  assetClass: string;
  sector: string | null;
  industry: string | null;
  summary: string;
  website: string | null;
  employees: number | null;
  headquarters: string | null;
  currency: string;
  executives: Executive[];
  multiples: Multiple[];
  analyst: AnalystView | null;
  peers: PeerRow[];
  options: OptionSnapshot | null;
  price: number | null;
  change: number | null;
  changePct: number | null;
  week52High: number | null;
  week52Low: number | null;
  volume: number | null;
  turnoverLocal: number | null;
  turnoverCurrency: string | null;
  turnoverUsd: number | null;
  fxPair: string | null;
  fxRate: number | null;
  turnoverStatus: "ok" | "unavailable" | "pending";
  turnoverReason: string | null;
  forwardPE: number | null;
  priceToBook: number | null;
  taxonomyLabel: string | null;
  taxonomySource: string | null;
  gicsCode: string | null;
  descriptionSource: string | null;
  events: CompanyEvent[];
  eventsStatus: "ok" | "unavailable" | "pending";
  eventsReason: string | null;
  peersStatus: "ok" | "unavailable" | "pending";
  peersReason: string | null;
  peersSource: string | null;
  marketCap: number | null;
  enterpriseValue: number | null;
  beta: number | null;
  dividendYield: number | null;
  eps: number | null;
  revenue: number | null;
  netIncome: number | null;
  sample: boolean;
}

export interface LineItem {
  key: string;
  label: string;
  values: Array<number | null>;
  unit: string;
  bold: boolean;
  indent: number;
}

export interface Statements {
  symbol: string;
  currency: string;
  periods: string[];
  periodEnds: string[];
  income: LineItem[];
  balance: LineItem[];
  cashflow: LineItem[];
  ratios: LineItem[];
  notes: string[];
  sample: boolean;
  applicable: boolean;
}

export interface NewsItem {
  id: string;
  headline: string;
  source: string;
  url: string;
  publishedAt: string;
  summary: string;
  tickers: string[];
  assetClass: string;
  sentiment: "BULLISH" | "BEARISH" | "NEUTRAL";
  impact: number;
  breaking: boolean;
  keywords: string[];
  sample: boolean;
}

export interface Filing {
  symbol: string;
  form: string;
  filed: string;
  description: string;
  accession: string | null;
  url: string;
  insider: string | null;
  sample: boolean;
}

export interface MacroPoint {
  id: string;
  symbol: string | null;
  name: string;
  group: "equity" | "rate" | "fx" | "commodity" | "crypto";
  value: number | null;
  change: number | null;
  changePct: number | null;
  changeBp: number | null;
  unit: string;
  spark: number[];
  sample: boolean;
}

export interface YieldPoint {
  tenor: string;
  years: number;
  value: number | null;
}

export interface WeiBoard {
  points: MacroPoint[];
  curve: YieldPoint[];
  spread2s10s: number | null;
  spreadChangeBp: number | null;
}

export interface EcoEvent {
  id: string;
  date: string;
  time: string;
  region: string;
  event: string;
  category: "CPI" | "LABOR" | "RATES" | "PMI" | "OTHER";
  importance: "high" | "medium";
  consensus: number | null;
  actual: number | null;
  prior: number | null;
  unit: string;
  consensusSample: boolean;
  actualSample: boolean;
  area?: "US" | "EA" | "ASIA";
  source?: string | null;
  sourceTime?: string | null;
  consensusText?: string | null;
  actualText?: string | null;
  priorText?: string | null;
}

export interface DividendPrint {
  exDate: string;
  amount: number;
}

export interface DividendBoard {
  symbol: string;
  currency: string | null;
  yieldPct: number | null;
  annualRate: number | null;
  lastAmount: number | null;
  lastExDate: string | null;
  payDate: string | null;
  history: DividendPrint[];
}

export interface EstimateRow {
  period: string;
  label: string;
  epsAvg: number | null;
  epsLow: number | null;
  epsHigh: number | null;
  revenueAvg: number | null;
  growthPct: number | null;
  analysts: number | null;
}

export interface SurpriseRow {
  date: string;
  epsEstimate: number | null;
  epsActual: number | null;
  surprisePct: number | null;
}

export interface EarningsBoard {
  symbol: string;
  currency: string | null;
  nextDate: string | null;
  nextTime: string | null;
  nextSourceTime: string | null;
  estimates: EstimateRow[];
  surprises: SurpriseRow[];
}

export interface RatingMix {
  period: string;
  label: string;
  strongBuy: number | null;
  buy: number | null;
  hold: number | null;
  sell: number | null;
  strongSell: number | null;
}

export interface AnalystBoard {
  symbol: string;
  currency: string | null;
  consensus: string | null;
  meanScore: number | null;
  analysts: number | null;
  targetLow: number | null;
  targetMean: number | null;
  targetMedian: number | null;
  targetHigh: number | null;
  ratings: RatingMix[];
}

export interface ResearchBoard {
  dividends: DividendBoard;
  earnings: EarningsBoard;
  analyst: AnalystBoard;
}

export interface EcoSeries {
  id: string;
  name: string;
  value: number | null;
  unit: string;
  change: number | null;
  spark: number[];
}

export interface EcoBoard {
  events: EcoEvent[];
  series: EcoSeries[];
  note: string;
}

export interface Brief {
  generatedAt: string;
  title: string;
  markdown: string;
  sample: boolean;
}

export interface SearchHit {
  symbol: string;
  name: string;
  assetClass: string;
  exchange: string;
  label: string;
}

export interface SymbolBundle {
  symbol: string;
  profile: Section<CompanyProfile>;
  statements: Section<Statements>;
  history: Section<History>;
  news: Section<NewsItem[]>;
}

export interface Providers {
  market: string;
  macro: string;
  news: string;
  live: boolean;
  snapshotAsOf: string | null;
  keys: Record<string, boolean>;
  cache: { entries: number; fresh: number };
}

export interface DashboardRow {
  name: string;
  symbol: string | null;
  group: string;
  assetClass: string;
  price: number | null;
  change: number | null;
  changePct: number | null;
  previousClose: number | null;
  currency: string | null;
  session: string | null;
  status: "ok" | "unavailable" | "pending";
  reason: string | null;
  provider: string | null;
  link: boolean;
  basis: string | null;
}

export interface MoverRow {
  symbol: string;
  name: string;
  label: string;
  price: number | null;
  change: number | null;
  changePct: number | null;
  volume: number | null;
  currency: string;
  assetClass: string;
}

export interface Movers {
  active: MoverRow[];
  rise: MoverRow[];
  drop: MoverRow[];
  activity: "volume";
  activityNote: string;
  changeNote: string;
  universe: number;
  attempted: number;
  quoted: number;
  ready: boolean;
}

export interface DashboardBoard {
  strip: DashboardRow[];
  movers: Movers;
  fx: DashboardRow[];
}

export interface Bootstrap {
  quotes: Section<Quote[]>;
  news: Section<NewsItem[]>;
  wei: Section<WeiBoard>;
  eco: Section<EcoBoard>;
  bundle: SymbolBundle;
  serverTime: string;
  providers: Providers;
}

export interface CommodityRow {
  name: string;
  symbol: string;
  contract: string | null;
  venue: string | null;
  currency: string | null;
  price: number | null;
  change: number | null;
  changePct: number | null;
  previousClose: number | null;
  dayHigh: number | null;
  dayLow: number | null;
  volume: number | null;
  status: "ok" | "unavailable";
  reason: string | null;
  source: string;
}

export interface CommodityBoard {
  rows: CommodityRow[];
  note: string;
}

export interface CentralBankRow {
  id: string;
  bank: string;
  rateLabel: string;
  rateText: string | null;
  asOf: string | null;
  nextDecision: string | null;
  nextHkt: string | null;
  source: string;
  status: "ok" | "partial" | "unavailable";
  note: string | null;
}

export interface CentralBankBoard {
  rows: CentralBankRow[];
  note: string;
}

export interface CotRow {
  id: string;
  label: string;
  market: string;
  group: string;
  reportDate: string | null;
  openInterest: number | null;
  category: string;
  long: number | null;
  short: number | null;
  spread: number | null;
  net: number | null;
  netChange: number | null;
  source: string;
  status: "ok" | "unavailable";
  note: string | null;
}

export interface CotBoard {
  rows: CotRow[];
  reportDate: string | null;
  note: string;
}

export interface IndexMonitorRow {
  symbol: string;
  name: string;
  region: string;
  currency: string;
  price: number | null;
  change: number | null;
  changePct: number | null;
  previousClose: number | null;
  status: "ok" | "unavailable" | "pending";
  reason: string | null;
}

export interface IndexMonitorBoard {
  rows: IndexMonitorRow[];
  omitted: Array<{ symbol: string; reason: string }>;
  note: string;
}

export interface OptionContract {
  contract: string | null;
  side: "call" | "put";
  strike: number;
  last: number | null;
  bid: number | null;
  ask: number | null;
  volume: number | null;
  openInterest: number | null;
  impliedVolatility: number | null;
  inTheMoney: boolean | null;
}

export interface OptionChainBoard {
  symbol: string;
  available: boolean;
  expiry: string | null;
  expiries: string[];
  underlying: number | null;
  calls: OptionContract[];
  puts: OptionContract[];
  reason: string | null;
  note: string;
}

export type FuncCode = "DES" | "GP" | "FA" | "N" | "DVD" | "EE" | "ANR" | "ECO" | "WMI" | "OMON";
export type MarketCode = "CB" | "COT";
export type LayoutMode = 1 | 2 | 3 | 4;
export type NewsSource = "ALL" | "REUTERS" | "BLOOMBERG" | "WSJ" | "YAHOO" | "NIKKEI" | "SCMP" | "RTHK" | "HKMA" | "FT";
export type NewsAsset = "ALL" | "Equities" | "Macro/Rates" | "Asia/EM" | "Tech" | "Energy";
