"""Ticker normalization, peer maps, and the local symbol catalog."""

from __future__ import annotations

import re

DEFAULT_WATCHLIST = [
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
]

# Asia benchmarks that already sit at the end of DEFAULT_WATCHLIST. They remain
# in the book. Mover ranks use every other name and do not drop equities.
ASIA_INDEX_SYMBOLS = (
    "^302000-USD-STRD",
    "^899903-USD-STRD",
    "^899800-USD-STRD",
    "^SPASIA50",
    "^DJAT",
    "^N225",
    "^AXJO",
    "^AORD",
    "^AXKO",
    "^NZ50",
    "000001.SS",
    "399001.SZ",
    "000300.SS",
    "399006.SZ",
    "000688.SS",
    "000905.SS",
    "^HSCE",
    "^HSI",
    "HSTECH.HK",
    "^KS11",
    "^KQ11",
    "^KS200",
    "^TWII",
    "^STI",
    "^JKSE",
    "^SET.BK",
    "^KLSE",
    "PSEI.PS",
    "^VNINDEX.VN",
    "ASEAN40.FGI",
    "^NSEI",
    "^BSESN",
    "^CRSLDX",
)

WEI_SYMBOLS = [
    ("^GSPC", "S&P 500", "equity"),
    ("^IXIC", "Nasdaq Composite", "equity"),
    ("^DJI", "Dow Jones", "equity"),
    ("^HSI", "Hang Seng", "equity"),
    ("^N225", "Nikkei 225", "equity"),
    ("^FTSE", "FTSE 100", "equity"),
    ("^GDAXI", "DAX", "equity"),
    ("DX-Y.NYB", "US Dollar Index", "fx"),
    ("CL=F", "WTI Crude", "commodity"),
    ("GC=F", "Gold", "commodity"),
    ("BTC-USD", "Bitcoin", "crypto"),
]

RATE_SYMBOLS = {"^TNX", "^FVX", "^TYX", "^IRX"}

PEER_MAP: dict[str, list[str]] = {
    "AAPL": ["MSFT", "GOOGL", "AMZN", "META", "AVGO"],
    "MSFT": ["AAPL", "GOOGL", "AMZN", "ORCL", "CRM"],
    "NVDA": ["AMD", "AVGO", "TSM", "QCOM", "ARM"],
    "GOOGL": ["META", "AMZN", "MSFT", "AAPL", "CRM"],
    "AMZN": ["MSFT", "GOOGL", "META", "BABA", "AAPL"],
    "META": ["GOOGL", "AMZN", "SNAP", "AAPL", "MSFT"],
    "AMD": ["NVDA", "AVGO", "INTC", "QCOM", "TSM"],
    "AVGO": ["NVDA", "AMD", "TSM", "QCOM", "AMAT"],
    "0700.HK": ["9988.HK", "BABA", "3690.HK", "1810.HK", "JD"],
    "9988.HK": ["0700.HK", "BABA", "JD", "3690.HK", "9618.HK"],
    "SPY": ["QQQ", "DIA", "IWM", "EFA", "VTI"],
    "QQQ": ["SPY", "QQQM", "XLK", "SMH", "IWM"],
}

CATALOG: list[dict[str, str]] = [
    {"symbol": "AAPL", "name": "Apple Inc.", "assetClass": "equity", "exchange": "NASDAQ", "currency": "USD"},
    {"symbol": "MSFT", "name": "Microsoft Corp.", "assetClass": "equity", "exchange": "NASDAQ", "currency": "USD"},
    {"symbol": "NVDA", "name": "NVIDIA Corp.", "assetClass": "equity", "exchange": "NASDAQ", "currency": "USD"},
    {"symbol": "GOOGL", "name": "Alphabet Inc.", "assetClass": "equity", "exchange": "NASDAQ", "currency": "USD"},
    {"symbol": "AMZN", "name": "Amazon.com Inc.", "assetClass": "equity", "exchange": "NASDAQ", "currency": "USD"},
    {"symbol": "META", "name": "Meta Platforms Inc.", "assetClass": "equity", "exchange": "NASDAQ", "currency": "USD"},
    {"symbol": "AMD", "name": "Advanced Micro Devices", "assetClass": "equity", "exchange": "NASDAQ", "currency": "USD"},
    {"symbol": "AVGO", "name": "Broadcom Inc.", "assetClass": "equity", "exchange": "NASDAQ", "currency": "USD"},
    {"symbol": "TSM", "name": "Taiwan Semiconductor", "assetClass": "equity", "exchange": "NYSE", "currency": "USD"},
    {"symbol": "ORCL", "name": "Oracle Corp.", "assetClass": "equity", "exchange": "NYSE", "currency": "USD"},
    {"symbol": "CRM", "name": "Salesforce Inc.", "assetClass": "equity", "exchange": "NYSE", "currency": "USD"},
    {"symbol": "TSLA", "name": "Tesla Inc.", "assetClass": "equity", "exchange": "NASDAQ", "currency": "USD"},
    {"symbol": "JPM", "name": "JPMorgan Chase", "assetClass": "equity", "exchange": "NYSE", "currency": "USD"},
    {"symbol": "XOM", "name": "Exxon Mobil", "assetClass": "equity", "exchange": "NYSE", "currency": "USD"},
    {"symbol": "BABA", "name": "Alibaba Group", "assetClass": "equity", "exchange": "NYSE", "currency": "USD"},
    {"symbol": "0700.HK", "name": "Tencent Holdings", "assetClass": "equity", "exchange": "HKEX", "currency": "HKD"},
    {"symbol": "9988.HK", "name": "Alibaba Group HK", "assetClass": "equity", "exchange": "HKEX", "currency": "HKD"},
    {"symbol": "3690.HK", "name": "Meituan", "assetClass": "equity", "exchange": "HKEX", "currency": "HKD"},
    {"symbol": "1810.HK", "name": "Xiaomi", "assetClass": "equity", "exchange": "HKEX", "currency": "HKD"},
    {"symbol": "ASML.AS", "name": "ASML Holding", "assetClass": "equity", "exchange": "EURONEXT", "currency": "EUR"},
    {"symbol": "SAP.DE", "name": "SAP SE", "assetClass": "equity", "exchange": "XETRA", "currency": "EUR"},
    {"symbol": "MC.PA", "name": "LVMH", "assetClass": "equity", "exchange": "EURONEXT", "currency": "EUR"},
    {"symbol": "JPL.NS", "name": "Jio Platforms", "assetClass": "equity", "exchange": "NSE", "currency": "INR"},
    {"symbol": "LICI.NS", "name": "Life Insurance Corp of India", "assetClass": "equity", "exchange": "NSE", "currency": "INR"},
    {"symbol": "INFY.NS", "name": "Infosys", "assetClass": "equity", "exchange": "NSE", "currency": "INR"},
    {"symbol": "688041.SS", "name": "Hygon Information Technology", "assetClass": "equity", "exchange": "SSE", "currency": "CNY"},
    {"symbol": "544937.BO", "name": "National Stock Exchange of India", "assetClass": "equity", "exchange": "BSE", "currency": "INR"},
    {"symbol": "WPM.TO", "name": "Wheaton Precious Metals", "assetClass": "equity", "exchange": "TSX", "currency": "CAD"},
    {"symbol": "FNV.TO", "name": "Franco-Nevada", "assetClass": "equity", "exchange": "TSX", "currency": "CAD"},
    {"symbol": "1303.TW", "name": "Nan Ya Plastics", "assetClass": "equity", "exchange": "TWSE", "currency": "TWD"},
    {"symbol": "BPAC11.SA", "name": "Banco BTG Pactual", "assetClass": "equity", "exchange": "B3", "currency": "BRL"},
    {"symbol": "GLE.PA", "name": "Societe Generale", "assetClass": "equity", "exchange": "EURONEXT", "currency": "EUR"},
    {"symbol": "7741.T", "name": "HOYA", "assetClass": "equity", "exchange": "TSE", "currency": "JPY"},
    {"symbol": "HOLN.SW", "name": "Holcim", "assetClass": "equity", "exchange": "SIX", "currency": "CHF"},
    {"symbol": "SPY", "name": "SPDR S&P 500 ETF", "assetClass": "etf", "exchange": "NYSE", "currency": "USD"},
    {"symbol": "QQQ", "name": "Invesco QQQ Trust", "assetClass": "etf", "exchange": "NASDAQ", "currency": "USD"},
    {"symbol": "DIA", "name": "SPDR Dow Jones ETF", "assetClass": "etf", "exchange": "NYSE", "currency": "USD"},
    {"symbol": "IWM", "name": "iShares Russell 2000", "assetClass": "etf", "exchange": "NYSE", "currency": "USD"},
    {"symbol": "^GSPC", "name": "S&P 500", "assetClass": "index", "exchange": "INDEX", "currency": "USD"},
    {"symbol": "^IXIC", "name": "Nasdaq Composite", "assetClass": "index", "exchange": "INDEX", "currency": "USD"},
    {"symbol": "^DJI", "name": "Dow Jones Industrial", "assetClass": "index", "exchange": "INDEX", "currency": "USD"},
    {"symbol": "^HSI", "name": "Hang Seng", "assetClass": "index", "exchange": "INDEX", "currency": "HKD"},
    {"symbol": "^N225", "name": "Nikkei 225", "assetClass": "index", "exchange": "INDEX", "currency": "JPY"},
    {"symbol": "^FTSE", "name": "FTSE 100", "assetClass": "index", "exchange": "INDEX", "currency": "GBP"},
    {"symbol": "^GDAXI", "name": "DAX", "assetClass": "index", "exchange": "INDEX", "currency": "EUR"},
    {"symbol": "^NDX", "name": "NASDAQ 100", "assetClass": "index", "exchange": "INDEX", "currency": "USD"},
    {"symbol": "^STOXX50E", "name": "Euro Stoxx 50", "assetClass": "index", "exchange": "INDEX", "currency": "EUR"},
    {"symbol": "000300.SS", "name": "CSI 300", "assetClass": "index", "exchange": "INDEX", "currency": "CNY"},
    {"symbol": "^KS11", "name": "KOSPI", "assetClass": "index", "exchange": "INDEX", "currency": "KRW"},
    {"symbol": "^AXJO", "name": "S&P/ASX 200", "assetClass": "index", "exchange": "INDEX", "currency": "AUD"},
    {"symbol": "^TNX", "name": "US 10Y Yield", "assetClass": "rate", "exchange": "INDEX", "currency": "USD"},
    {"symbol": "USDJPY=X", "name": "USD/JPY", "assetClass": "fx", "exchange": "FX", "currency": "JPY"},
    {"symbol": "GBPUSD=X", "name": "GBP/USD", "assetClass": "fx", "exchange": "FX", "currency": "USD"},
    {"symbol": "USDCHF=X", "name": "USD/CHF", "assetClass": "fx", "exchange": "FX", "currency": "CHF"},
    {"symbol": "USDCAD=X", "name": "USD/CAD", "assetClass": "fx", "exchange": "FX", "currency": "CAD"},
    {"symbol": "AUDUSD=X", "name": "AUD/USD", "assetClass": "fx", "exchange": "FX", "currency": "USD"},
    {"symbol": "NZDUSD=X", "name": "NZD/USD", "assetClass": "fx", "exchange": "FX", "currency": "USD"},
    {"symbol": "USDSEK=X", "name": "USD/SEK", "assetClass": "fx", "exchange": "FX", "currency": "SEK"},
    {"symbol": "USDNOK=X", "name": "USD/NOK", "assetClass": "fx", "exchange": "FX", "currency": "NOK"},
    {"symbol": "DX-Y.NYB", "name": "US Dollar Index", "assetClass": "fx", "exchange": "INDEX", "currency": "USD"},
    {"symbol": "USDHKD=X", "name": "USD / HKD", "assetClass": "fx", "exchange": "FX", "currency": "HKD"},
    {"symbol": "EURUSD=X", "name": "EUR / USD", "assetClass": "fx", "exchange": "FX", "currency": "USD"},
    {"symbol": "GC=F", "name": "Gold", "assetClass": "commodity", "exchange": "COMEX", "currency": "USD"},
    {"symbol": "CL=F", "name": "WTI Crude", "assetClass": "commodity", "exchange": "NYMEX", "currency": "USD"},
    {"symbol": "BTC-USD", "name": "Bitcoin", "assetClass": "crypto", "exchange": "CRYPTO", "currency": "USD"},
]

_BY_SYMBOL = {row["symbol"]: row for row in CATALOG}

_EXCHANGE_SUFFIX = {
    "HK": ".HK",
    "LN": ".L",
    "NA": ".AS",
    "GR": ".DE",
    "GY": ".DE",
    "FP": ".PA",
    "JP": ".T",
    "US": "",
    "UW": "",
    "UN": "",
    "UA": "",
    "UQ": "",
}


def normalize_symbol(raw: str | None) -> str:
    if not raw:
        return ""
    text = raw.strip().upper()
    text = text.replace(" EQUITY", "").replace(" INDEX", "").replace(" CURNCY", "").replace(" COMDTY", "")
    text = re.sub(r"\s+", " ", text).strip()
    if not text:
        return ""
    parts = text.split(" ")
    if len(parts) == 2 and parts[1] in _EXCHANGE_SUFFIX:
        base, exch = parts
        suffix = _EXCHANGE_SUFFIX[exch]
        if exch == "HK" and base.replace(".", "").isdigit():
            return base.split(".")[0].zfill(4) + ".HK"
        return base + suffix
    if re.fullmatch(r"\d{1,5}", text):
        return text.zfill(4) + ".HK"
    return text


def catalog_row(symbol: str) -> dict[str, str] | None:
    return _BY_SYMBOL.get(symbol)


def equity_universe() -> list[str]:
    """Cash names in the default book, preserving order. Asia indices stay on the book."""
    blocked = set(ASIA_INDEX_SYMBOLS)
    return [symbol for symbol in DEFAULT_WATCHLIST if symbol not in blocked]


def classify(symbol: str, quote_type: str | None = None) -> str:
    row = catalog_row(symbol)
    if row:
        return row["assetClass"]
    if symbol in RATE_SYMBOLS:
        return "rate"
    if symbol.startswith("^"):
        return "index"
    if symbol.endswith("-USD"):
        return "crypto"
    if symbol.endswith("=X") or symbol in {"DX-Y.NYB"}:
        return "fx"
    if symbol.endswith("=F"):
        return "commodity"
    if quote_type and quote_type.upper() in {"ETF", "MUTUALFUND"}:
        return "etf"
    return "equity"


def currency_for(symbol: str, hinted: str | None = None) -> str:
    if symbol in RATE_SYMBOLS:
        return "USD"
    row = catalog_row(symbol)
    if row:
        return row["currency"]
    if hinted and hinted not in {"", "None"}:
        return hinted
    if symbol.endswith(".HK"):
        return "HKD"
    if symbol.endswith(".T"):
        return "JPY"
    if symbol.endswith(".L"):
        return "GBP"
    if symbol.endswith((".DE", ".PA", ".AS")):
        return "EUR"
    return "USD"


def name_for(symbol: str, hinted: str | None = None) -> str:
    row = catalog_row(symbol)
    if row:
        return row["name"]
    if hinted and hinted not in {"", "None"}:
        return hinted
    return symbol


def exchange_for(symbol: str, hinted: str | None = None) -> str:
    if hinted and hinted not in {"", "None"}:
        return hinted
    row = catalog_row(symbol)
    return row["exchange"] if row else ""


def bloomberg_label(symbol: str) -> str:
    asset = classify(symbol)
    if symbol.endswith(".HK"):
        core = symbol[:-3].lstrip("0") or "0"
        return f"{core} HK"
    if symbol.endswith(".L"):
        return f"{symbol[:-2]} LN"
    if symbol.endswith(".AS"):
        return f"{symbol[:-3]} NA"
    if symbol.endswith(".DE"):
        return f"{symbol[:-3]} GR"
    if symbol.endswith(".PA"):
        return f"{symbol[:-3]} FP"
    if symbol.endswith(".T"):
        return f"{symbol[:-2]} JP"
    if symbol.startswith("^"):
        return f"{symbol[1:]} Index"
    if symbol.endswith("=X"):
        return f"{symbol[:-2]} Curncy"
    if symbol.endswith("=F"):
        return f"{symbol[:-2]} Comdty"
    if symbol.endswith("-USD"):
        return f"{symbol[:-4]} Curncy"
    if asset == "index":
        return f"{symbol} Index"
    return f"{symbol} US"


def peers_for(symbol: str) -> list[str]:
    mapped = PEER_MAP.get(symbol)
    if mapped:
        return [item for item in mapped if item != symbol]
    asset = classify(symbol)
    if asset == "equity":
        return [item for item in ["AAPL", "MSFT", "NVDA", "GOOGL", "AMZN"] if item != symbol]
    if asset == "etf":
        return [item for item in ["SPY", "QQQ", "IWM", "DIA", "EFA"] if item != symbol]
    return []


def search_catalog(query: str, limit: int = 12) -> list[dict[str, str]]:
    needle = query.strip().upper()
    if not needle:
        return CATALOG[:limit]
    normalized = normalize_symbol(needle)
    hits: list[dict[str, str]] = []
    for row in CATALOG:
        blob = f"{row['symbol']} {row['name']} {bloomberg_label(row['symbol'])}".upper()
        if needle in blob or normalized == row["symbol"] or needle in bloomberg_label(row["symbol"]).upper():
            hits.append(row)
    if not hits and normalized:
        asset = classify(normalized)
        hits.append(
            {
                "symbol": normalized,
                "name": name_for(normalized),
                "assetClass": asset,
                "exchange": exchange_for(normalized),
                "currency": currency_for(normalized),
            }
        )
    return hits[:limit]


NAME_TO_TICKER = {
    "apple": "AAPL",
    "iphone": "AAPL",
    "nvidia": "NVDA",
    "microsoft": "MSFT",
    "alphabet": "GOOGL",
    "google": "GOOGL",
    "amazon": "AMZN",
    "meta": "META",
    "facebook": "META",
    "tesla": "TSLA",
    "broadcom": "AVGO",
    "amd": "AMD",
    "tencent": "0700.HK",
    "alibaba": "9988.HK",
    "meituan": "3690.HK",
    "xiaomi": "1810.HK",
    "asml": "ASML.AS",
    "bitcoin": "BTC-USD",
    "gold": "GC=F",
    "crude": "CL=F",
    "wti": "CL=F",
    "hang seng": "^HSI",
    "nikkei": "^N225",
    "nasdaq": "^IXIC",
    "s&p": "^GSPC",
    "dow": "^DJI",
    "ftse": "^FTSE",
    "dax": "^GDAXI",
    "treasury": "^TNX",
    "fed ": "MACRO",
    "fomc": "MACRO",
}
