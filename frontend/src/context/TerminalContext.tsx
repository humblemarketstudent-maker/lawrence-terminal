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
    "AAPL", "MSFT", "NVDA", "GOOG", "AMZN", "SPCX", "2330.TW", "2222.SR",
    "META", "TSLA", "AVGO", "ANT", "LLY", "BRK-B", "WMT", "JPM",
    "005930.KS", "V", "MU", "AMD", "JNJ", "XOM", "000660.KS", "MA",
    "ABBV", "ASML.AS", "COST", "1398.HK", "KO", "PLTR", "CVX", "0700.HK",
    "601288.SS", "PG", "RO.SW", "CSCO", "688825.SS", "HD", "601939.SS", "MRK",
    "BAC", "GE", "ORCL", "0857.HK", "601988.SS", "UNH", "INTC", "PANW",
    "PM", "NOVN.SW", "HSBA.L", "AZN.L", "600519.SS", "SHEL.L", "NESN.SW", "RTX",
    "MS", "RY.TO", "OR.PA", "TXN", "CAT", "AMGN", "AMAT", "TMO",
    "NFLX", "7203.T", "SAP.DE", "WFC", "LIN", "GS", "LRCX", "IBM",
    "8306.T", "CRWD", "9988.HK", "ANET", "0941.HK", "GILD", "DIS", "MC.PA",
    "AXP", "SIE.DE", "DELL", "RELIANCE.NS", "ITX.MC", "MCD", "PEP", "VZ",
    "GEV", "QCOM", "C", "TD.TO", "TTE.PA", "ALV.DE", "BLK", "CBA.AX",
    "ABT", "BHP.AX", "APH", "ARM", "KLAC", "WELL", "SHOP.TO", "NOVO-B.CO",
    "TMUS", "NEE", "2454.TW", "UNP", "DE", "SAN.MC", "IBE.MC", "AIR.PA",
    "ADI", "6758.T", "9983.T", "CRM", "PFE", "SCHW", "3968.HK", "COP",
    "DHR", "TJX", "BMO.TO", "601088.SS", "T", "ABI.BR", "BX", "300750.SZ",
    "ISRG", "6501.T", "RMS.PA", "6098.T", "D05.SI", "CB", "8316.T", "ACN",
    "HDFCBANK.NS", "ULVR.L", "ABBN.SW", "DTE.DE", "SU.PA", "RR.L", "LMT", "PGR",
    "BHARTIARTL.NS", "SAF.PA", "UBSG.SW", "601318.SS", "UBER", "JPL.NS", "0883.HK", "VRTX",
    "601628.SS", "AI.PA", "SPGI", "601138.SS", "LOW", "BA", "BBVA.MC", "APP",
    "RIO.L", "BATS.L", "SAN.PA", "MO", "SPOT", "SYK", "ETN", "6857.T",
    "UCG.MI", "ADP", "PDD", "SCCO", "BMY", "INVE-B.ST", "MCK", "SBUX",
    "MRVL", "PLD", "ICICIBANK.NS", "CFR.SW", "8035.T", "8411.T", "8058.T", "ZURN.SW",
    "STX", "MDT", "PH", "600900.SS", "SO", "6861.T", "000333.SZ", "CME",
    "BKNG", "601328.SS", "BP.L", "SBIN.NS", "ENR.F", "COF", "NEM", "9984.T",
    "BNP.PA", "WDC", "MAR", "ISP.MI", "NET", "CVS", "688256.SS", "ABNB",
    "PETR4.SA", "ENEL.MI", "HCA", "ENB.TO", "8766.T", "MRSH", "DUK", "BNS.TO",
    "601658.SS", "FTNT", "GSK.L", "CS.PA", "BNY", "TCS.NS", "ICE", "REGN",
    "8001.T", "MMM", "1299.HK", "GD", "WM", "MPC", "EQIX", "SNOW",
    "SNDK", "600028.SS", "1120.SR", "NOW", "UPS", "601899.SS", "NFTN", "CNQ.TO",
    "CSX", "PSX", "CM.TO", "O39.SI", "2317.TW", "CMCSA", "MRNA", "USB",
    "0981.HK", "VLO", "EQNR.OL", "BN.TO", "ADBE", "1810.HK", "300308.SZ", "CTAS",
    "GLW", "MSI", "0728.HK", "002594.SZ", "EMR", "SPG", "TT", "ITUB4.SA",
    "2308.TW", "PNC", "AEM.TO", "CABK.MC", "PWR", "ECL", "SHW", "EL.PA",
    "HWM", "BAM.TO", "MDLZ", "AMT", "KKR", "9432.T", "CDI.PA", "ELV",
    "ATCO-B.ST", "INGA.AS", "285A.T", "RCL", "MCO", "WMB", "CEG", "TRV",
    "CDNS", "MNST", "8031.T", "NG.L", "JCI", "HLT", "GMEXICOB.MX", "CP.TO",
    "WBC.AX", "ITW", "SNPS", "NOC", "MUV2.DE", "CL", "RACE.MI", "EPD",
    "CVNA", "ANZ.AX", "ENI.MI", "TGT", "MELI", "WBD", "ORLY", "RSG",
    "EOG", "4519.T", "CNR.TO", "SU.TO", "NAB.AX", "AJG", "AON", "AMXB.MX",
    "NSC", "4502.T", "601998.SS", "SLB", "DASH", "G.MI", "FDX", "FCX",
    "APO", "HON", "BAJFINANCE.NS", "LLOY.L", "GM", "MRK.DE", "CI", "INTU",
    "GLEN.L", "ROST", "BA.L", "KMI", "BARC.L", "APD", "REL.L", "9434.T",
    "DG.PA", "MFC.TO", "DHL.DE", "PRX.AS", "2359.HK", "AEP", "VRT", "3711.TW",
    "9999.HK", "VIC.VN", "402340.KS", "COR", "ALL", "7182.T", "GWW", "KMB",
    "ENGI.PA", "DELTA.BK", "9633.HK", "CSL.AX", "VOLV-A.ST", "ET", "PSA", "TRP.TO",
    "BSX", "LSEG.L", "CAH", "7974.T", "CRH", "688041.SS", "URI", "9433.T",
    "DLR", "2914.T", "4063.T", "TDG", "601166.SS", "NXPI", "MET", "DB1.DE",
    "AFL", "544937.BO", "NU", "TEL", "LNG", "NWG.L", "ARGX.BR", "IFX.DE",
    "CPG.L", "MPWR", "DBK.DE", "2388.HK", "FAST", "HOOD", "EW", "LT.NS",
    "NDAQ", "EMIRATESNBD.AE", "UCB.VI", "NDA-FI.HE", "TRGP", "6503.T", "DDOG", "D",
    "2881.TW", "BDX", "ABX.TO", "WPM.TO", "CMI", "WES.AX", "GWO.TO", "0388.HK",
    "002475.SZ", "TFC", "1303.TW", "1180.SR", "PCAR", "L.TO", "7011.T", "NUE",
    "O", "6981.T", "1211.SR", "002371.SZ", "MPLX", "BAYN.DE", "600030.SS", "MQG.AX",
    "IDXX", "DGE.L", "IMO.TO", "HPE", "LONN.SW", "373220.KS", "DAL", "NKE",
    "GRMN", "OKE", "LICI.NS", "STAN.L", "ATD.TO", "AZO", "Z74.SI", "MDLN",
    "OXY", "EOAN.DE", "7010.SR", "HO.PA", "HINDUNILVR.NS", "KOTAKBANK.NS", "3690.HK", "NA.TO",
    "SHL.DE", "HONA", "SREN.SW", "AME", "600000.SS", "ADSK", "XEL", "BPAC11.SA",
    "CCEP.L", "ACA.PA", "SRE", "ETR", "GALD.SW", "HEIA.AS", "FANG", "VMRK",
    "A", "FERG", "KDP", "GLE.PA", "7741.T", "HOLN.SW", "INFY.NS", "FNV.TO",
    "^302000-USD-STRD", "^899903-USD-STRD", "^899800-USD-STRD", "^SPASIA50", "^DJAT", "^N225", "^AXJO", "^AORD",
    "^AXKO", "^NZ50", "000001.SS", "399001.SZ", "000300.SS", "399006.SZ", "000688.SS", "000905.SS",
    "^HSCE", "^HSI", "HSTECH.HK", "^KS11", "^KQ11", "^KS200", "^TWII", "^STI",
    "^JKSE", "^SET.BK", "^KLSE", "PSEI.PS", "^VNINDEX.VN", "ASEAN40.FGI", "^NSEI", "^BSESN",
    "^CRSLDX",
];
const STORAGE = "apex-terminal-v1";
const BOOK_VERSION = "2026-11-30";

type WatchDensity = "compact" | "full";

interface Prefs {
  symbol: string;
  func: FuncCode;
  layout: LayoutMode;
  linked: boolean;
  timeframe: string;
  watchlist: string[];
  bookVersion: string;
  density: WatchDensity;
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
    };
    try {
      const raw = localStorage.getItem(STORAGE);
      if (!raw) return base;
      const parsed = JSON.parse(raw) as Partial<Prefs>;
      // Hard-refresh a tab stuck on an old bundle so bookVersion 2026-11-30 replaces the cached watchlist.
      const staleBook = parsed.bookVersion !== BOOK_VERSION;
      return {
        ...base,
        ...parsed,
        func: parsed.func && funcs.includes(parsed.func) ? parsed.func : "DES",
        watchlist: staleBook || !parsed.watchlist?.length ? base.watchlist : parsed.watchlist,
        bookVersion: BOOK_VERSION,
        density: parsed.density === "full" ? "full" : "compact",
        layout: parsed.layout && [1, 2, 3, 4].includes(parsed.layout) ? parsed.layout : 3,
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

  const loadSymbol = useCallback(
    async (next: string, frame = frameRef.current) => {
      setLoading(true);
      try {
        const bundle = await api.symbol(next, frame);
        applyBundle(bundle);
        setBanner(null);
      } catch (error) {
        setBanner(error instanceof Error ? error.message : "Symbol load failed. Showing the last book.");
      } finally {
        setLoading(false);
      }
    },
    [applyBundle],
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
    const prefsNext: Prefs = { symbol, func, layout, linked, timeframe, watchlist, bookVersion: BOOK_VERSION, density };
    localStorage.setItem(STORAGE, JSON.stringify(prefsNext));
  }, [symbol, func, layout, linked, timeframe, watchlist, density]);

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
      refresh,
      openBrief,
      setBriefOpen,
      setActiveNews,
      setHelpOpen,
      focusCommand,
    }),
    [
      symbol, func, layout, linked, timeframe, watchlist, density, quotes, news, symbolNews, newsMeta, symbolNewsMeta,
      quoteMeta, wei, weiMeta, eco, ecoMeta, profile, profileMeta, statements, statementsMeta, history, historyMeta,
      filings, filingsMeta, providers, loading, refreshing, banner, briefOpen, brief, briefLoading, activeNews,
      helpOpen, activeQuote, setFunc, setLayout, setLinked, setTimeframe, selectTicker, runCommand, addTicker,
      removeTicker, setDensity, refresh, openBrief, focusCommand,
    ],
  );

  return <TerminalContext.Provider value={value}>{children}</TerminalContext.Provider>;
}

export function useTerminal() {
  const value = useContext(TerminalContext);
  if (!value) throw new Error("useTerminal must be used inside TerminalProvider");
  return value;
}
