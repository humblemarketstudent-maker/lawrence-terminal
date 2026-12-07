import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState, type ReactNode, type RefObject } from "react";
import { api } from "../lib/api.ts";
import { parseCommand } from "../lib/command.ts";
import type {
  Brief,
  CompanyProfile,
  EcoBoard,
  Filing,
  FuncCode,
  History,
  LayoutMode,
  Meta,
  NewsItem,
  Providers,
  Quote,
  Statements,
  SymbolBundle,
  WeiBoard,
} from "../types.ts";

const DEFAULT_WATCHLIST = [
    "AAPL", "GOOG", "NVDA", "MSFT", "AMZN", "SPCX", "2330.TW", "2222.SR",
    "ANT", "TSLA", "META", "AVGO", "LLY", "BRK-B", "WMT", "005930.KS",
    "JPM", "MU", "V", "AMD", "XOM", "000660.KS", "JNJ", "MA",
    "ASML.AS", "ABBV", "601939.SS", "COST", "CSCO", "PLTR", "CVX", "KO",
    "PG", "688825.SS", "601288.SS", "RO.SW", "0700.HK", "PANW", "MRK", "HD",
    "1398.HK", "601988.SS", "GE", "UNH", "BAC", "INTC", "ORCL", "PM",
    "NOVN.SW", "AZN.L", "600519.SS", "HSBA.L", "RTX", "CRWD", "SHEL.L", "CAT",
    "OR.PA", "NESN.SW", "MS", "AMGN", "TMO", "RY.TO", "TXN", "7203.T",
    "IBM", "AMAT", "ANET", "LRCX", "LIN", "WFC", "SAP.DE", "NFLX",
    "GS", "8306.T", "DELL", "0857.HK", "DIS", "SIE.DE", "GILD", "0941.HK",
    "9988.HK", "MC.PA", "GEV", "AXP", "ITX.MC", "MCD", "VZ", "APH",
    "RELIANCE.NS", "BHP.AX", "C", "CBA.AX", "TTE.PA", "KLAC", "ALV.DE", "PEP",
    "WELL", "2454.TW", "NEE", "TD.TO", "NOVO-B.CO", "SHOP.TO", "DE", "ABT",
    "UNP", "TMUS", "BLK", "QCOM", "ARM", "AIR.PA", "IBE.MC", "ADI",
    "SAN.MC", "3968.HK", "PFE", "DHR", "601088.SS", "COP", "6501.T", "SCHW",
    "ABI.BR", "T", "6758.T", "9983.T", "TJX", "601628.SS", "ACN", "BX",
    "ABBN.SW", "RR.L", "6098.T", "RMS.PA", "SU.PA", "D05.SI", "ISRG", "8316.T",
    "LMT", "CB", "CRM", "HDFCBANK.NS", "ULVR.L", "300750.SZ", "DTE.DE", "JPL.NS",
    "VRTX", "SAF.PA", "NET", "BHARTIARTL.NS", "MRVL", "601318.SS", "SPGI", "LOW",
    "UBSG.SW", "BA", "AI.PA", "ETN", "BMY", "PGR", "MO", "UBER",
    "FTNT", "RIO.L", "SCCO", "BATS.L", "SPOT", "SAN.PA", "BBVA.MC", "ICICIBANK.NS",
    "APP", "0883.HK", "IBKR", "ADP", "UCG.MI", "6857.T", "PLD", "SBUX",
    "STX", "MCK", "INVE-B.ST", "601138.SS", "CFR.SW", "8058.T", "SYK", "PH",
    "8035.T", "PDD", "ENR.F", "601328.SS", "NEM", "8411.T", "WDC", "SNDK",
    "ZURN.SW", "6861.T", "MDT", "600900.SS", "CME", "BP.L", "9984.T", "BKNG",
    "SBIN.NS", "SO", "BMO.TO", "BNP.PA", "CVS", "MAR", "ENB.TO", "ABNB",
    "000333.SZ", "ISP.MI", "ENEL.MI", "COF", "601658.SS", "REGN", "GSK.L", "285A.T",
    "SNOW", "8766.T", "600028.SS", "DUK", "MRNA", "MPC", "MRSH", "GD",
    "CS.PA", "UPS", "BNS.TO", "EQIX", "PETR4.SA", "8001.T", "VLO", "MMM",
    "TCS.NS", "002594.SZ", "PWR", "ICE", "1299.HK", "BNY", "HCA", "CM.TO",
    "PSX", "1120.SR", "GLW", "WM", "CSX", "BN.TO", "601899.SS", "CNQ.TO",
    "688256.SS", "2317.TW", "2308.TW", "O39.SI", "MSI", "EQNR.OL", "TT", "AEM.TO",
    "EMR", "WMB", "HWM", "MNST", "USB", "CTAS", "RCL", "SPG",
    "ECL", "NOW", "SHW", "9432.T", "CEG", "AMT", "KKR", "CMCSA",
    "JCI", "BAM.TO", "EL.PA", "ADBE", "MCO", "CABK.MC", "PNC", "MDLZ",
    "INGA.AS", "ELV", "CDI.PA", "NG.L", "TRV", "WBC.AX", "CP.TO", "NOC",
    "8031.T", "HLT", "ANZ.AX", "ITW", "CVNA", "EPD", "CDNS", "TGT",
    "601998.SS", "ATCO-B.ST", "GMEXICOB.MX", "ITUB4.SA", "BA.L", "1810.HK", "CL", "NAB.AX",
    "SU.TO", "SNPS", "MUV2.DE", "EOG", "FCX", "402340.KS", "3711.TW", "300308.SZ",
    "CNR.TO", "4519.T", "RSG", "ENI.MI", "NSC", "FDX", "ARGX.BR", "2359.HK",
    "MELI", "MRK.DE", "DASH", "AJG", "KMI", "HON", "VRT", "4502.T",
    "GLEN.L", "ORLY", "AMXB.MX", "REL.L", "INTU", "ENGI.PA", "BAJFINANCE.NS", "G.MI",
    "CI", "9434.T", "DHL.DE", "SLB", "GM", "RACE.MI", "APO", "BARC.L",
    "APD", "AON", "AEP", "URI", "DG.PA", "TRP.TO", "LLOY.L", "688041.SS",
    "MFC.TO", "GWW", "PRX.AS", "COR", "7182.T", "2914.T", "VIC.VN", "VOLV-A.ST",
    "NXPI", "KMB", "DDOG", "9633.HK", "DELTA.BK", "TRGP", "9999.HK", "TDG",
    "LNG", "IFX.DE", "ET", "ALL", "ROST", "4063.T", "9433.T", "LSEG.L",
    "MPWR", "6503.T", "DLR", "BSX", "CRH", "UCB.VI", "BE", "EMIRATESNBD.AE",
    "7011.T", "CSL.AX", "WPM.TO", "PSA", "1303.TW", "CPG.L", "2388.HK", "MET",
    "CAH", "FAST", "HOOD", "TEL", "601166.SS", "EW", "NSE.BO", "7974.T",
    "ABX.TO", "NDAQ", "NUE", "DB1.DE", "AFL", "LT.NS", "D", "CMI",
    "HPE", "6981.T", "DBK.DE", "002371.SZ", "NWG.L", "PCAR", "MQG.AX", "600030.SS",
    "1211.SR", "1180.SR", "BDX", "NDA-FI.HE", "BAYN.DE", "GWO.TO", "0388.HK", "DGE.L",
    "MPLX", "WES.AX", "OKE", "NU", "IMO.TO", "HO.PA", "L.TO", "O",
    "IDXX", "KOTAKBANK.NS", "LONN.SW", "GRMN", "HINDUNILVR.NS", "002475.SZ", "0981.HK", "AME",
    "009150.KS", "TFC", "NA.TO", "LICI.NS", "STAN.L", "373220.KS", "ATD.TO", "7010.SR",
    "DAL", "OXY", "EOAN.DE", "2881.TW", "SHL.DE", "GALD.SW", "SRE", "CCEP.L",
    "HEIA.AS", "GLE.PA", "ETR", "7741.T", "XEL", "LITE", "HONA", "600000.SS",
    "CVE.TO", "A", "FNV.TO", "ACA.PA", "NKE", "Z74.SI", "HUM", "RWE.DE",
    "VMRK", "MDLN", "INFY.NS", "FANG", "AZO", "3690.HK", "ADSK", "LHX",
    "HOLN.SW", "KDP", "FERG", "WAB", "0728.HK", "^302000-USD-STRD", "^899903-USD-STRD", "^899800-USD-STRD",
    "^SPASIA50", "^DJAT", "^N225", "^AXJO", "^AORD", "^AXKO", "^NZ50", "000001.SS",
    "399001.SZ", "000300.SS", "399006.SZ", "000688.SS", "000905.SS", "^HSCE", "^HSI", "HSTECH.HK",
    "^KS11", "^KQ11", "^KS200", "^TWII", "^STI", "^JKSE", "^SET.BK", "^KLSE",
    "PSEI.PS", "^VNINDEX.VN", "ASEAN40.FGI", "^NSEI", "^BSESN", "^CRSLDX",
];
const STORAGE = "apex-terminal-v1";
const BOOK_VERSION = "2026-12-07";

type WatchDensity = "compact" | "full";
export type WatchSortKey = "book" | "label" | "last" | "change" | "volume";
export type WatchSortDir = "asc" | "desc";

const SORT_KEYS: WatchSortKey[] = ["book", "label", "last", "change", "volume"];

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
    const funcs: FuncCode[] = ["DES", "GP", "FA", "N", "FIL", "WEI", "ECO"];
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
      // Hard-refresh a tab stuck on an old bundle so bookVersion 2026-12-07 replaces the cached watchlist.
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
  wei: WeiBoard | null;
  weiMeta: Meta | null;
  eco: EcoBoard | null;
  ecoMeta: Meta | null;
  profile: CompanyProfile | null;
  profileMeta: Meta | null;
  statements: Statements | null;
  statementsMeta: Meta | null;
  history: History | null;
  historyMeta: Meta | null;
  filings: Filing[];
  filingsMeta: Meta | null;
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
  const [wei, setWei] = useState<WeiBoard | null>(null);
  const [weiMeta, setWeiMeta] = useState<Meta | null>(null);
  const [eco, setEco] = useState<EcoBoard | null>(null);
  const [ecoMeta, setEcoMeta] = useState<Meta | null>(null);
  const [profile, setProfile] = useState<CompanyProfile | null>(null);
  const [profileMeta, setProfileMeta] = useState<Meta | null>(null);
  const [statements, setStatements] = useState<Statements | null>(null);
  const [statementsMeta, setStatementsMeta] = useState<Meta | null>(null);
  const [history, setHistory] = useState<History | null>(null);
  const [historyMeta, setHistoryMeta] = useState<Meta | null>(null);
  const [filings, setFilings] = useState<Filing[]>([]);
  const [filingsMeta, setFilingsMeta] = useState<Meta | null>(null);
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
    setFilings(bundle.filings.data);
    setFilingsMeta(bundle.filings.meta);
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
        setWei(payload.wei.data);
        setWeiMeta(payload.wei.meta);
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
        .wei()
        .then((section) => {
          setWei(section.data);
          setWeiMeta(section.meta);
        })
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
      await api.refresh(watchRef.current, "all", frameRef.current);
      const payload = await api.bootstrap(symbolRef.current, frameRef.current);
      mergeQuotes(payload.quotes.data);
      setQuoteMeta(payload.quotes.meta);
      setNews(payload.news.data);
      setNewsMeta(payload.news.meta);
      setWei(payload.wei.data);
      setWeiMeta(payload.wei.meta);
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
      wei,
      weiMeta,
      eco,
      ecoMeta,
      profile,
      profileMeta,
      statements,
      statementsMeta,
      history,
      historyMeta,
      filings,
      filingsMeta,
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
      symbol, func, layout, linked, timeframe, watchlist, density, recents, sortKey, sortDir, quotes, news, symbolNews, newsMeta, symbolNewsMeta,
      quoteMeta, wei, weiMeta, eco, ecoMeta, profile, profileMeta, statements, statementsMeta, history, historyMeta,
      filings, filingsMeta, providers, loading, refreshing, banner, briefOpen, brief, briefLoading, activeNews,
      helpOpen, activeQuote, setFunc, setLayout, setLinked, setTimeframe, selectTicker, runCommand, addTicker,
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
