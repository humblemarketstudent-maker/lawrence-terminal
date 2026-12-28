import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState, type ReactNode, type RefObject } from "react";
import { api } from "../lib/api.ts";
import { parseCommand } from "../lib/command.ts";
import type {
  Brief,
  CompanyProfile,
  EcoBoard,
  FuncCode,
  History,
  MarketCode,
  LayoutMode,
  Meta,
  NewsItem,
  Providers,
  Quote,
  Statements,
  SymbolBundle,
} from "../types.ts";

const DEFAULT_WATCHLIST = [
    "AAPL", "GOOG", "NVDA", "MSFT", "AMZN", "SPCX", "ANT", "AVGO",
    "META", "2222.SR", "2330.TW", "TSLA", "BRK-B", "LLY", "WMT", "MU",
    "005930.KS", "AMD", "JPM", "V", "000660.KS", "XOM", "JNJ", "MA",
    "ASML.AS", "CSCO", "ABBV", "PLTR", "COST", "601939.SS", "688825.SS", "PG",
    "KO", "PANW", "0700.HK", "CVX", "601288.SS", "ORCL", "RO.SW", "GE",
    "1398.HK", "MRK", "HD", "601988.SS", "BAC", "INTC", "UNH", "ANET",
    "NOVN.SW", "600519.SS", "PM", "TXN", "RTX", "AZN.L", "TMO", "CRWD",
    "MS", "SHEL.L", "IBM", "CAT", "HSBA.L", "AMAT", "OR.PA", "AMGN",
    "NFLX", "NESN.SW", "RY.TO", "LRCX", "7203.T", "GS", "WFC", "SAP.DE",
    "LIN", "DELL", "DIS", "0857.HK", "GEV", "0941.HK", "SHOP.TO", "8306.T",
    "ARM", "SIE.DE", "VZ", "9988.HK", "AXP", "MCD", "KLAC", "ITX.MC",
    "GILD", "APH", "MC.PA", "PEP", "BHP.AX", "WELL", "ALV.DE", "C",
    "RELIANCE.NS", "ABT", "QCOM", "TTE.PA", "ADI", "2454.TW", "TMUS", "TD.TO",
    "NEE", "NOVO-B.CO", "BLK", "CBA.AX", "AIR.PA", "DE", "UNP", "IBE.MC",
    "601088.SS", "3968.HK", "DHR", "APP", "6501.T", "SCHW", "9984.T", "T",
    "SAN.MC", "MRVL", "COP", "TJX", "6758.T", "RR.L", "ABI.BR", "PFE",
    "HDFCBANK.NS", "9983.T", "601628.SS", "601318.SS", "SU.PA", "ISRG", "ABBN.SW", "DTE.DE",
    "6098.T", "300750.SZ", "STX", "BX", "FTNT", "LMT", "IBKR", "SAF.PA",
    "JPL.NS", "ULVR.L", "WDC", "8316.T", "CB", "BHARTIARTL.NS", "NET", "SPGI",
    "VRTX", "0883.HK", "ACN", "RMS.PA", "6857.T", "PGR", "ETN", "UBSG.SW",
    "D05.SI", "ICICIBANK.NS", "MO", "UCG.MI", "CRM", "PLD", "RIO.L", "PDD",
    "SAN.PA", "BA", "AI.PA", "SPOT", "ADP", "LOW", "MCK", "UBER",
    "BBVA.MC", "BATS.L", "SCCO", "INVE-B.ST", "SBUX", "6861.T", "8035.T", "PH",
    "ENR.F", "8058.T", "ZURN.SW", "MDT", "BKNG", "601138.SS", "601328.SS", "CFR.SW",
    "8411.T", "BMY", "CME", "SBIN.NS", "600900.SS", "SYK", "NEM", "ABNB",
    "BNP.PA", "BP.L", "SO", "REGN", "ENB.TO", "SNDK", "SNOW", "ENEL.MI",
    "EQIX", "000333.SZ", "MAR", "ISP.MI", "COF", "BN.TO", "HCA", "CS.PA",
    "600028.SS", "002594.SZ", "BMO.TO", "CVS", "601658.SS", "VLO", "TCS.NS", "601899.SS",
    "GD", "PWR", "8766.T", "MRSH", "8001.T", "ICE", "MPC", "PETR4.SA",
    "DUK", "MRNA", "GSK.L", "CEG", "GLW", "PSX", "MMM", "HWM",
    "1120.SR", "BNS.TO", "285A.T", "2317.TW", "BNY", "CMCSA", "WM", "UPS",
    "CM.TO", "MSI", "AMT", "1299.HK", "SNPS", "CNQ.TO", "WMB", "EQNR.OL",
    "EMR", "CTAS", "CDNS", "CSX", "9432.T", "688256.SS", "CVNA", "RCL",
    "TT", "MNST", "JCI", "ECL", "KKR", "AEM.TO", "O39.SI", "SPG",
    "8031.T", "NOW", "2308.TW", "SHW", "USB", "MCO", "BAM.TO", "CDI.PA",
    "ELV", "NG.L", "MDLZ", "ADBE", "GMEXICOB.MX", "EPD", "NOC", "INGA.AS",
    "1810.HK", "CPG.L", "300308.SZ", "PNC", "ATCO-B.ST", "HLT", "TRV", "ITW",
    "MUV2.DE", "CABK.MC", "CP.TO", "EL.PA", "601998.SS", "BA.L", "SU.TO", "CL",
    "TGT", "MPWR", "DASH", "BAJFINANCE.NS", "ITUB4.SA", "2359.HK", "RSG", "VRT",
    "MELI", "AMXB.MX", "9434.T", "DDOG", "EOG", "INTU", "WBC.AX", "FCX",
    "PRX.AS", "KMI", "ANZ.AX", "4519.T", "NSE.BO", "HON", "REL.L", "AJG",
    "GM", "ENI.MI", "G.MI", "CNR.TO", "MRK.DE", "NSC", "ARGX.BR", "FDX",
    "GLEN.L", "ENGI.PA", "NAB.AX", "402340.KS", "3711.TW", "VIC.VN", "9633.HK", "RACE.MI",
    "IFX.DE", "TRP.TO", "TDG", "ORLY", "DG.PA", "NXPI", "7011.T", "URI",
    "688041.SS", "DHL.DE", "AON", "9999.HK", "BARC.L", "4502.T", "AEP", "APO",
    "CI", "COR", "GWW", "LLOY.L", "DLR", "SLB", "HOOD", "9433.T",
    "MFC.TO", "ET", "TRGP", "2914.T", "BSX", "6503.T", "VOLV-A.ST", "LSEG.L",
    "LT.NS", "APD", "688235.SS", "7974.T", "4063.T", "EMIRATESNBD.AE", "HPE", "ALL",
    "ROST", "DELTA.BK", "KMB", "BE", "LITE", "6981.T", "LNG", "NDAQ",
    "CAH", "373220.KS", "NU", "TEL", "601166.SS", "EW", "7182.T", "WPM.TO",
    "PSA", "CSL.AX", "002371.SZ", "NUE", "FAST", "DB1.DE", "CMI", "UCB.VI",
    "HO.PA", "600030.SS", "NWG.L", "2388.HK", "1211.SR", "005380.KS", "COHR", "MPLX",
    "D", "1180.SR", "BAYN.DE", "CRH", "GWO.TO", "DBK.DE", "LONN.SW", "LICI.NS",
    "0388.HK", "KEYS", "002475.SZ", "ABX.TO", "NDA-FI.HE", "OKE", "BDX", "SUNPHARMA.NS",
    "MQG.AX", "009150.KS", "AFL", "KOTAKBANK.NS", "MET", "IDXX", "O", "HINDUNILVR.NS",
    "AME", "L.TO", "DGE.L", "ATD.TO", "0981.HK", "MDLN", "PCAR", "IMO.TO",
    "7010.SR", "HONA", "NA.TO", "WES.AX", "DAL", "BIP", "2881.TW", "3690.HK",
    "GRMN", "SHL.DE", "EOAN.DE", "Z74.SI", "A", "HUM", "600000.SS", "GLE.PA",
    "STAN.L", "RBLX", "CCEP.L", "0728.HK", "SRE", "7741.T", "VMRK", "TFC",
    "OXY", "SREN.SW", "XEL",
    "^302000-USD-STRD", "^899903-USD-STRD", "^899800-USD-STRD", "^SPASIA50", "^DJAT", "^N225", "^AXJO", "^AORD",
    "^AXKO", "^NZ50", "000001.SS", "399001.SZ", "000300.SS", "399006.SZ", "000688.SS", "000905.SS",
    "^HSCE", "^HSI", "HSTECH.HK", "^KS11", "^KQ11", "^KS200", "^TWII", "^STI",
    "^JKSE", "^SET.BK", "^KLSE", "PSEI.PS", "^VNINDEX.VN", "ASEAN40.FGI", "^NSEI", "^BSESN",
    "^CRSLDX",
];
const STORAGE = "apex-terminal-v1";
const BOOK_VERSION = "2026-12-21b";

type WatchDensity = "compact" | "full";
export type WatchSortKey = "book" | "label" | "last" | "change" | "volume" | "cap";
export type WatchSortDir = "asc" | "desc";

const SORT_KEYS: WatchSortKey[] = ["book", "label", "last", "change", "volume", "cap"];

function cleanRecents(value: unknown): string[] {
  if (!Array.isArray(value)) return [];
  const out: string[] = [];
  for (const item of value) {
    if (typeof item !== "string") continue;
    const symbol = item.trim();
    if (!symbol || symbol.length > 24 || out.includes(symbol)) continue;
    out.push(symbol);
    if (out.length === 10) break;
  }
  return out;
}

interface Prefs {
  symbol: string;
  func: FuncCode;
  layout: LayoutMode;
  linked: boolean;
  timeframe: string;
  watchlist: string[];
  bookVersion: string;
  density: WatchDensity;
  recents: string[];
  sortKey: WatchSortKey;
  sortDir: WatchSortDir;
}

function loadPrefs(): Prefs {
    const funcs: FuncCode[] = ["DES", "GP", "FA", "N", "DVD", "EE", "ANR", "ECO"];
    const base: Prefs = {
      symbol: "AAPL",
      func: "DES",
      layout: 3,
      linked: true,
      timeframe: "1Y",
      watchlist: DEFAULT_WATCHLIST,
      bookVersion: BOOK_VERSION,
      density: "compact",
      recents: [],
      sortKey: "book",
      sortDir: "desc",
    };
    try {
      const raw = localStorage.getItem(STORAGE);
      if (!raw) return base;
      const parsed = JSON.parse(raw) as Partial<Prefs>;
      // Hard-refresh a tab stuck on an old bundle so bookVersion 2026-12-21b replaces the cached watchlist.
      const staleBook = parsed.bookVersion !== BOOK_VERSION;
      return {
        ...base,
        ...parsed,
        func: parsed.func && funcs.includes(parsed.func) ? parsed.func : "DES",
        watchlist: staleBook || !parsed.watchlist?.length ? base.watchlist : parsed.watchlist,
        bookVersion: BOOK_VERSION,
        density: parsed.density === "full" ? "full" : "compact",
        layout: parsed.layout && [1, 2, 3, 4].includes(parsed.layout) ? parsed.layout : 3,
        recents: cleanRecents(parsed.recents),
        sortKey: parsed.sortKey && SORT_KEYS.includes(parsed.sortKey) ? parsed.sortKey : "book",
        sortDir: parsed.sortDir === "asc" ? "asc" : "desc",
      };
  } catch {
    return base;
  }
}

interface TerminalValue {
  symbol: string;
  func: FuncCode;
  marketView: MarketCode;
  layout: LayoutMode;
  linked: boolean;
  timeframe: string;
  watchlist: string[];
  visibleWatchlist: string[];
  density: WatchDensity;
  recents: string[];
  sortKey: WatchSortKey;
  sortDir: WatchSortDir;
  quotes: Record<string, Quote>;
  news: NewsItem[];
  symbolNews: NewsItem[];
  newsMeta: Meta | null;
  symbolNewsMeta: Meta | null;
  quoteMeta: Meta | null;
  eco: EcoBoard | null;
  ecoMeta: Meta | null;
  profile: CompanyProfile | null;
  profileMeta: Meta | null;
  statements: Statements | null;
  statementsMeta: Meta | null;
  history: History | null;
  historyMeta: Meta | null;
  providers: Providers | null;
  loading: boolean;
  refreshing: boolean;
  banner: string | null;
  briefOpen: boolean;
  brief: Brief | null;
  briefLoading: boolean;
  activeNews: NewsItem | null;
  helpOpen: boolean;
  commandRef: RefObject<HTMLInputElement | null>;
  activeQuote: Quote | null;
  setFunc: (func: FuncCode) => void;
  setMarketView: (view: MarketCode) => void;
  setLayout: (layout: LayoutMode) => void;
  setLinked: (linked: boolean) => void;
  setTimeframe: (timeframe: string) => void;
  selectTicker: (symbol: string) => void;
  runCommand: (input: string) => string | null;
  addTicker: (raw: string) => Promise<void>;
  removeTicker: (symbol: string) => void;
  setDensity: (density: WatchDensity) => void;
  setSort: (key: WatchSortKey) => void;
  setVisibleWatchlist: (symbols: string[]) => void;
  stepWatchlist: (delta: number) => void;
  refresh: () => Promise<void>;
  openBrief: () => Promise<void>;
  setBriefOpen: (open: boolean) => void;
  setActiveNews: (item: NewsItem | null) => void;
  setHelpOpen: (open: boolean) => void;
  focusCommand: () => void;
}

const TerminalContext = createContext<TerminalValue | null>(null);

export function TerminalProvider({ children }: { children: ReactNode }) {
  const [prefs] = useState(loadPrefs);
  const [symbol, setSymbol] = useState(prefs.symbol);
  const [func, setFuncState] = useState<FuncCode>(prefs.func);
  const [marketView, setMarketViewState] = useState<MarketCode>("CB");
  const [layout, setLayoutState] = useState<LayoutMode>(prefs.layout);
  const [linked, setLinkedState] = useState(prefs.linked);
  const [timeframe, setTimeframeState] = useState(prefs.timeframe);
  const [watchlist, setWatchlist] = useState<string[]>(prefs.watchlist);
  const [visibleWatchlist, setVisibleWatchlistState] = useState<string[]>(prefs.watchlist);
  const [density, setDensityState] = useState<WatchDensity>(prefs.density);
  const [recents, setRecents] = useState<string[]>(prefs.recents);
  const [sortKey, setSortKeyState] = useState<WatchSortKey>(prefs.sortKey);
  const [sortDir, setSortDirState] = useState<WatchSortDir>(prefs.sortDir);
  const [quotes, setQuotes] = useState<Record<string, Quote>>({});
  const [news, setNews] = useState<NewsItem[]>([]);
  const [symbolNews, setSymbolNews] = useState<NewsItem[]>([]);
  const [newsMeta, setNewsMeta] = useState<Meta | null>(null);
  const [symbolNewsMeta, setSymbolNewsMeta] = useState<Meta | null>(null);
  const [quoteMeta, setQuoteMeta] = useState<Meta | null>(null);
  const [eco, setEco] = useState<EcoBoard | null>(null);
  const [ecoMeta, setEcoMeta] = useState<Meta | null>(null);
  const [profile, setProfile] = useState<CompanyProfile | null>(null);
  const [profileMeta, setProfileMeta] = useState<Meta | null>(null);
  const [statements, setStatements] = useState<Statements | null>(null);
  const [statementsMeta, setStatementsMeta] = useState<Meta | null>(null);
  const [history, setHistory] = useState<History | null>(null);
  const [historyMeta, setHistoryMeta] = useState<Meta | null>(null);
  const [providers, setProviders] = useState<Providers | null>(null);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [banner, setBanner] = useState<string | null>(null);
  const [briefOpen, setBriefOpen] = useState(false);
  const [brief, setBrief] = useState<Brief | null>(null);
  const [briefLoading, setBriefLoading] = useState(false);
  const [activeNews, setActiveNews] = useState<NewsItem | null>(null);
  const [helpOpen, setHelpOpen] = useState(false);
  const commandRef = useRef<HTMLInputElement>(null);
  const watchRef = useRef(watchlist);
  const symbolRef = useRef(symbol);
  const frameRef = useRef(timeframe);
  useEffect(() => {
    watchRef.current = watchlist;
    symbolRef.current = symbol;
    frameRef.current = timeframe;
  }, [watchlist, symbol, timeframe]);

  const mergeQuotes = useCallback((list: Quote[]) => {
    setQuotes((current) => {
      const next = { ...current };
      for (const quote of list) next[quote.symbol] = quote;
      return next;
    });
  }, []);

  const applyBundle = useCallback((bundle: SymbolBundle) => {
    setSymbol(bundle.symbol);
    setProfile(bundle.profile.data);
    setProfileMeta(bundle.profile.meta);
    setStatements(bundle.statements.data);
    setStatementsMeta(bundle.statements.meta);
    setHistory(bundle.history.data);
    setHistoryMeta(bundle.history.meta);
    setSymbolNews(bundle.news.data);
    setSymbolNewsMeta(bundle.news.meta);
  }, []);

  const pushRecent = useCallback((next: string) => {
    const symbolName = next.trim();
    if (!symbolName) return;
    setRecents((current) => [symbolName, ...current.filter((item) => item !== symbolName)].slice(0, 10));
  }, []);

  const loadSymbol = useCallback(
    async (next: string, frame = frameRef.current) => {
      setLoading(true);
      try {
        const bundle = await api.symbol(next, frame);
        applyBundle(bundle);
        pushRecent(bundle.symbol);
        setBanner(null);
      } catch (error) {
        setBanner(error instanceof Error ? error.message : "Symbol load failed. Showing the last book.");
      } finally {
        setLoading(false);
      }
    },
    [applyBundle, pushRecent],
  );

  useEffect(() => {
    let cancelled = false;
    api
        .bootstrap(prefs.symbol, prefs.timeframe)
      .then((payload) => {
        if (cancelled) return;
        mergeQuotes(payload.quotes.data);
        setQuoteMeta(payload.quotes.meta);
        setNews(payload.news.data);
        setNewsMeta(payload.news.meta);
        setEco(payload.eco.data);
        setEcoMeta(payload.eco.meta);
        setProviders(payload.providers);
        applyBundle(payload.bundle);
        setBanner(null);
      })
      .catch(() => {
        if (!cancelled) setBanner("Desk feed unreachable. Retry with R once the API is up.");
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [applyBundle, mergeQuotes]);

  useEffect(() => {
    const upgrade = () => {
      api
        .symbol(symbolRef.current, frameRef.current)
        .then((bundle) => applyBundle(bundle))
        .catch(() => undefined);
      api
        .eco()
        .then((section) => {
          setEco(section.data);
          setEcoMeta(section.meta);
        })
        .catch(() => undefined);
    };
    const timers = [4000, 14000].map((delay) => window.setTimeout(upgrade, delay));
    return () => timers.forEach((id) => window.clearTimeout(id));
  }, [applyBundle]);

  useEffect(() => {
    const pull = () => {
      api
        .quotes(watchRef.current)
        .then((section) => {
          mergeQuotes(section.data);
          setQuoteMeta(section.meta);
        })
        .catch(() => undefined);
    };
    const early = [2500, 7000].map((delay) => window.setTimeout(pull, delay));
    const timer = window.setInterval(pull, 20000);
    return () => {
      early.forEach((id) => window.clearTimeout(id));
      window.clearInterval(timer);
    };
  }, [mergeQuotes]);

  useEffect(() => {
    const timer = window.setInterval(() => {
      api
        .news()
        .then((section) => {
          setNews(section.data);
          setNewsMeta(section.meta);
        })
        .catch(() => undefined);
    }, 60000);
    return () => window.clearInterval(timer);
  }, []);

  useEffect(() => {
    const prefsNext: Prefs = {
      symbol, func, layout, linked, timeframe, watchlist, bookVersion: BOOK_VERSION, density, recents, sortKey, sortDir,
    };
    localStorage.setItem(STORAGE, JSON.stringify(prefsNext));
  }, [symbol, func, layout, linked, timeframe, watchlist, density, recents, sortKey, sortDir]);

  const setFunc = useCallback((next: FuncCode) => setFuncState(next), []);
  const setMarketView = useCallback((next: MarketCode) => setMarketViewState(next), []);
  const setLayout = useCallback((next: LayoutMode) => setLayoutState(next), []);
  const setLinked = useCallback((next: boolean) => setLinkedState(next), []);

  const setTimeframe = useCallback(
    (next: string) => {
      setTimeframeState(next);
      void loadSymbol(symbolRef.current, next);
    },
    [loadSymbol],
  );

  const selectTicker = useCallback(
    (next: string) => {
      if (!linked) {
        setBanner("Panels are unlinked. Toggle LINK to push a ticker across the desk.");
        return;
      }
      setBanner(null);
      void loadSymbol(next);
    },
    [linked, loadSymbol],
  );

  const openBrief = useCallback(async () => {
    setBriefOpen(true);
    setBriefLoading(true);
    try {
      const note = await api.brief(watchRef.current);
      setBrief(note);
    } catch (error) {
      setBanner(error instanceof Error ? error.message : "Brief failed.");
    } finally {
      setBriefLoading(false);
    }
  }, []);

  const runCommand = useCallback(
    (input: string) => {
      const parsed = parseCommand(input);
      if ("error" in parsed) return parsed.error;
      if (parsed.func === "BRIEF") {
        void openBrief();
        return null;
      }
      if (parsed.func === "CB" || parsed.func === "COT") {
        setMarketViewState(parsed.func);
        return null;
      }
      setFuncState(parsed.func);
      if (parsed.symbol) void loadSymbol(parsed.symbol);
      return null;
    },
    [loadSymbol, openBrief],
  );

  const addTicker = useCallback(
    async (raw: string) => {
      const query = raw.trim();
      if (!query) return;
      try {
        const hits = await api.search(query);
        const next = hits[0]?.symbol ?? query.toUpperCase();
        setWatchlist((current) => (current.includes(next) ? current : [...current, next]));
        const section = await api.quotes([next]);
        mergeQuotes(section.data);
        if (linked) void loadSymbol(next);
      } catch (error) {
        setBanner(error instanceof Error ? error.message : "Could not add that ticker.");
      }
    },
    [linked, loadSymbol, mergeQuotes],
  );

  const removeTicker = useCallback((next: string) => {
    setWatchlist((current) => current.filter((item) => item !== next));
  }, []);

  const setDensity = useCallback((next: WatchDensity) => setDensityState(next), []);

  const setVisibleWatchlist = useCallback((symbols: string[]) => {
    setVisibleWatchlistState(symbols);
  }, []);

  const stepWatchlist = useCallback(
    (delta: number) => {
      const list = visibleWatchlist.length ? visibleWatchlist : watchlist;
      if (!list.length) return;
      const index = list.indexOf(symbolRef.current);
      const nextIndex = index < 0 ? (delta > 0 ? 0 : list.length - 1) : Math.min(Math.max(index + delta, 0), list.length - 1);
      const next = list[nextIndex];
      if (next && next !== symbolRef.current) selectTicker(next);
    },
    [selectTicker, visibleWatchlist, watchlist],
  );

  const setSort = useCallback((key: WatchSortKey) => {
    if (key === "book") {
      setSortKeyState("book");
      setSortDirState("desc");
      return;
    }
    if (sortKey === key) {
      setSortDirState(sortDir === "asc" ? "desc" : "asc");
      return;
    }
    setSortKeyState(key);
    setSortDirState(key === "label" ? "asc" : "desc");
  }, [sortDir, sortKey]);

  const refresh = useCallback(async () => {
    setRefreshing(true);
    try {
      await api.refresh(watchRef.current, "all", frameRef.current);
      const payload = await api.bootstrap(symbolRef.current, frameRef.current);
      mergeQuotes(payload.quotes.data);
      setQuoteMeta(payload.quotes.meta);
      setNews(payload.news.data);
      setNewsMeta(payload.news.meta);
      setEco(payload.eco.data);
      setEcoMeta(payload.eco.meta);
      setProviders(payload.providers);
      applyBundle(payload.bundle);
      setBanner(null);
    } catch (error) {
      setBanner(error instanceof Error ? error.message : "Refresh failed. Showing the last book.");
    } finally {
      setRefreshing(false);
    }
  }, [applyBundle, mergeQuotes]);

  const focusCommand = useCallback(() => {
    commandRef.current?.focus();
    commandRef.current?.select();
  }, []);

  const activeQuote = quotes[symbol] ?? null;

  const value = useMemo<TerminalValue>(
    () => ({
      symbol,
      func,
      marketView,
      layout,
      linked,
      timeframe,
      watchlist,
      visibleWatchlist,
      density,
      recents,
      sortKey,
      sortDir,
      quotes,
      news,
      symbolNews,
      newsMeta,
      symbolNewsMeta,
      quoteMeta,
      eco,
      ecoMeta,
      profile,
      profileMeta,
      statements,
      statementsMeta,
      history,
      historyMeta,
      providers,
      loading,
      refreshing,
      banner,
      briefOpen,
      brief,
      briefLoading,
      activeNews,
      helpOpen,
      commandRef,
      activeQuote,
      setFunc,
      setMarketView,
      setLayout,
      setLinked,
      setTimeframe,
      selectTicker,
      runCommand,
      addTicker,
      removeTicker,
      setDensity,
      setSort,
      setVisibleWatchlist,
      stepWatchlist,
      refresh,
      openBrief,
      setBriefOpen,
      setActiveNews,
      setHelpOpen,
      focusCommand,
    }),
    [
      symbol, func, marketView, layout, linked, timeframe, watchlist, visibleWatchlist, density, recents, sortKey, sortDir, quotes, news, symbolNews, newsMeta, symbolNewsMeta,
      quoteMeta, eco, ecoMeta, profile, profileMeta, statements, statementsMeta, history, historyMeta,
      providers, loading, refreshing, banner, briefOpen, brief, briefLoading, activeNews,
      helpOpen, activeQuote, setFunc, setMarketView, setLayout, setLinked, setTimeframe, selectTicker, runCommand, addTicker,
      removeTicker, setDensity, setSort, setVisibleWatchlist, stepWatchlist, refresh, openBrief, focusCommand,
    ],
  );

  return <TerminalContext.Provider value={value}>{children}</TerminalContext.Provider>;
}

export function useTerminal() {
  const value = useContext(TerminalContext);
  if (!value) throw new Error("useTerminal must be used inside TerminalProvider");
  return value;
}
