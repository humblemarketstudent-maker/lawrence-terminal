import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState, type ReactNode, type RefObject } from "react";
import { api } from "../lib/api.ts";
import { ASIA_WATCHLIST } from "../lib/asiaWatchlist.ts";
import { parseCommand, recentTicker } from "../lib/command.ts";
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
    "AAPL", "MSFT", "GOOG", "NVDA", "AMZN", "SPCX", "META", "2222.SR",
    "AVGO", "ANT", "2330.TW", "TSLA", "LLY", "BRK-B", "WMT", "005930.KS",
    "MU", "JPM", "V", "AMD", "000660.KS", "XOM", "JNJ", "MA",
    "ABBV", "ASML.AS", "601939.SS", "COST", "CSCO", "PLTR", "KO", "688825.SS",
    "PG", "0700.HK", "CVX", "601288.SS", "RO.SW", "PANW", "GE", "HD",
    "MRK", "1398.HK", "601988.SS", "BAC", "UNH", "ORCL", "INTC", "AZN.L",
    "NOVN.SW", "600519.SS", "PM", "RTX", "HSBA.L", "OR.PA", "SHEL.L", "NESN.SW",
    "IBM", "AMGN", "NFLX", "MS", "TXN", "RY.TO", "7203.T", "TMO",
    "AMAT", "CAT", "ANET", "CRWD", "LIN", "GS", "SAP.DE", "LRCX",
    "WFC", "DIS", "9988.HK", "SIE.DE", "0857.HK", "0941.HK", "8306.T", "SHOP.TO",
    "GILD", "MC.PA", "AXP", "MCD", "VZ", "ITX.MC", "BHP.AX", "DELL",
    "RELIANCE.NS", "KLAC", "WELL", "APH", "PEP", "ALV.DE", "NOVO-B.CO", "CBA.AX",
    "GEV", "ABT", "TTE.PA", "C", "TD.TO", "AIR.PA", "UNP", "DE",
    "2454.TW", "ARM", "BLK", "NEE", "TMUS", "3968.HK", "QCOM", "601088.SS",
    "IBE.MC", "ADI", "SAN.MC", "PFE", "DHR", "SCHW", "ABI.BR", "COP",
    "T", "601628.SS", "RR.L", "6501.T", "6758.T", "APP", "TJX", "9983.T",
    "HDFCBANK.NS", "SAF.PA", "SU.PA", "300750.SZ", "ABBN.SW", "6098.T", "ULVR.L", "ACN",
    "LMT", "BX", "ISRG", "DTE.DE", "RMS.PA", "JPL.NS", "BHARTIARTL.NS", "D05.SI",
    "601318.SS", "CB", "8316.T", "UCG.MI", "MRVL", "SPGI", "VRTX", "IBKR",
    "CRM", "UBSG.SW", "ICICIBANK.NS", "SPOT", "PDD", "PGR", "RIO.L", "LOW",
    "0883.HK", "SAN.PA", "FTNT", "AI.PA", "BA", "MO", "9984.T", "BBVA.MC",
    "BATS.L", "ETN", "MCK", "UBER", "ADP", "SCCO", "BMY", "PLD",
    "INVE-B.ST", "6857.T", "PH", "SBUX", "STX", "8058.T", "CFR.SW", "BKNG",
    "SYK", "601328.SS", "SBIN.NS", "WDC", "ABNB", "ZURN.SW", "6861.T", "CME",
    "NEM", "600900.SS", "MDT", "ENR.F", "NET", "601138.SS", "8411.T", "BNP.PA",
    "BP.L", "8035.T", "REGN", "SO", "MAR", "ENEL.MI", "CS.PA", "ISP.MI",
    "000333.SZ", "ENB.TO", "TCS.NS", "BMO.TO", "CVS", "GSK.L", "COF", "601658.SS",
    "600028.SS", "ICE", "GD", "HCA", "002594.SZ", "MRSH", "DUK", "601899.SS",
    "EQIX", "SNDK", "1120.SR", "8766.T", "BNS.TO", "MMM", "WM", "8001.T",
    "MRNA", "1299.HK", "MPC", "PETR4.SA", "688256.SS", "SNOW", "CMCSA", "UPS",
    "HWM", "BNY", "CM.TO", "VLO", "BN.TO", "PSX", "MSI", "CNQ.TO",
    "PWR", "CSX", "CTAS", "RCL", "9432.T", "AEM.TO", "2317.TW", "GLW",
    "AMT", "TT", "285A.T", "EQNR.OL", "SPG", "CVNA", "O39.SI", "WMB",
    "SHW", "ECL", "EMR", "EL.PA", "MNST", "SNPS", "KKR", "CDI.PA",
    "CDNS", "MCO", "BAM.TO", "USB", "MDLZ", "NG.L", "INGA.AS", "CABK.MC",
    "HLT", "ADBE", "NOC", "JCI", "BA.L", "ELV", "8031.T", "CEG",
    "1810.HK", "WBC.AX", "ANZ.AX", "NOW", "MUV2.DE", "CP.TO", "PNC", "ITW",
    "GMEXICOB.MX", "TRV", "EPD", "ATCO-B.ST", "601998.SS", "CL", "BAJFINANCE.NS", "DASH",
    "2308.TW", "RSG", "ITUB4.SA", "TGT", "4519.T", "NAB.AX", "SU.TO", "MELI",
    "ARGX.BR", "9434.T", "FCX", "300308.SZ", "CNR.TO", "AMXB.MX", "INTU", "REL.L",
    "ORLY", "EOG", "PRX.AS", "HON", "MRK.DE", "NSC", "ENI.MI", "RACE.MI",
    "GLEN.L", "2359.HK", "4502.T", "VIC.VN", "ENGI.PA", "GM", "AJG", "G.MI",
    "DG.PA", "688041.SS", "TDG", "9633.HK", "FDX", "DHL.DE", "9999.HK", "402340.KS",
    "KMI", "COR", "BARC.L", "CI", "AON", "2914.T", "LLOY.L", "TRP.TO",
    "GWW", "VOLV-A.ST", "MPWR", "VRT", "AEP", "NSE.BO", "9433.T", "APD",
    "3711.TW", "APO", "URI", "SLB", "MFC.TO", "EMIRATESNBD.AE", "ET", "LSEG.L",
    "KMB", "7011.T", "BSX", "IFX.DE", "NXPI", "LNG", "DLR", "TRGP",
    "CPG.L", "DELTA.BK", "ALL", "LT.NS", "7974.T", "NDAQ", "CAH", "PSA",
    "4063.T", "601166.SS", "UCB.VI", "NU", "EW", "CSL.AX", "WPM.TO", "7182.T",
    "HO.PA", "6503.T", "ROST", "HOOD", "373220.KS", "CRH", "1211.SR", "FAST",
    "DDOG", "2388.HK", "NWG.L", "DB1.DE", "600030.SS", "TEL", "6981.T", "CMI",
    "MPLX", "DBK.DE", "AFL", "NDA-FI.HE", "0388.HK", "1180.SR", "ABX.TO", "MQG.AX",
    "DGE.L", "002371.SZ", "BDX", "3690.HK", "NUE", "BAYN.DE", "L.TO", "PCAR",
    "DAL", "KOTAKBANK.NS", "LONN.SW", "O", "D", "IDXX", "HINDUNILVR.NS", "MET",
    "LICI.NS", "HPE", "OKE", "WES.AX", "7010.SR", "0981.HK", "GWO.TO", "ATD.TO",
    "NA.TO", "EOAN.DE", "IMO.TO", "207940.KS", "1303.TW", "GRMN", "INFY.NS", "MDLN",
    "Z74.SI", "STAN.L", "AME", "SHL.DE", "CCEP.L", "009150.KS", "LITE", "2881.TW",
    "BE", "GALD.SW", "002475.SZ", "7741.T", "600000.SS", "HEIA.AS", "HONA", "VMRK",
    "RBLX", "GLE.PA", "NKE", "CMG", "0728.HK", "CVE.TO", "ACA.PA", "TFC",
    "AZO", "COHR", "KEYS", "RWE.DE", "SRE", "OXY", "^302000-USD-STRD", "^899903-USD-STRD",
    "^899800-USD-STRD", "^SPASIA50", "^DJAT", "^N225", "^AXJO", "^AORD", "^AXKO", "^NZ50",
    "000001.SS", "399001.SZ", "000300.SS", "399006.SZ", "000688.SS", "000905.SS", "^HSCE", "^HSI",
    "HSTECH.HK", "^KS11", "^KQ11", "^KS200", "^TWII", "^STI", "^JKSE", "^SET.BK",
    "^KLSE", "PSEI.PS", "^VNINDEX.VN", "ASEAN40.FGI", "^NSEI", "^BSESN", "^CRSLDX",
];
const STORAGE = "apex-terminal-v1";
const BOOK_VERSION = "2026-12-14b";

type WatchDensity = "compact" | "full";
export type WatchSortKey = "book" | "label" | "last" | "change" | "volume" | "cap";
export type WatchSortDir = "asc" | "desc";

const SORT_KEYS: WatchSortKey[] = ["book", "label", "last", "change", "volume", "cap"];

function cleanRecents(value: unknown): string[] {
  if (!Array.isArray(value)) return [];
  const out: string[] = [];
  for (const item of value) {
    if (typeof item !== "string") continue;
    const symbol = recentTicker(item);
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
    const funcs: FuncCode[] = ["DES", "GP", "FA", "N", "DVD", "EE", "ANR", "ECO", "WMI", "OMON"];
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
      // Hard-refresh a tab stuck on an old bundle so bookVersion 2026-12-14b replaces the cached watchlist.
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
    const symbolName = recentTicker(next);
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
        api.quotes([...ASIA_WATCHLIST]).then((section) => {
          if (!cancelled) mergeQuotes(section.data);
        }).catch(() => undefined);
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
        .quotes([...new Set([...watchRef.current, ...ASIA_WATCHLIST])])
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
      await api.refresh([...new Set([...watchRef.current, ...ASIA_WATCHLIST])], "all", frameRef.current);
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
      refresh,
      openBrief,
      setBriefOpen,
      setActiveNews,
      setHelpOpen,
      focusCommand,
    }),
    [
      symbol, func, marketView, layout, linked, timeframe, watchlist, density, recents, sortKey, sortDir, quotes, news, symbolNews, newsMeta, symbolNewsMeta,
      quoteMeta, eco, ecoMeta, profile, profileMeta, statements, statementsMeta, history, historyMeta,
      providers, loading, refreshing, banner, briefOpen, brief, briefLoading, activeNews,
      helpOpen, activeQuote, setFunc, setMarketView, setLayout, setLinked, setTimeframe, selectTicker, runCommand, addTicker,
      removeTicker, setDensity, setSort, refresh, openBrief, focusCommand,
    ],
  );

  return <TerminalContext.Provider value={value}>{children}</TerminalContext.Provider>;
}

export function useTerminal() {
  const value = useContext(TerminalContext);
  if (!value) throw new Error("useTerminal must be used inside TerminalProvider");
  return value;
}
