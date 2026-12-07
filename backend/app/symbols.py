"""Ticker normalization, peer maps, and the local symbol catalog."""

from __future__ import annotations

import re

DEFAULT_WATCHLIST = [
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
    {"symbol": "NSE.BO", "name": "National Stock Exchange of India", "assetClass": "equity", "exchange": "BSE", "currency": "INR"},
    {"symbol": "009150.KS", "name": "Samsung Electro-Mechanics", "assetClass": "equity", "exchange": "KRX", "currency": "KRW"},
    {"symbol": "CVE.TO", "name": "Cenovus Energy", "assetClass": "equity", "exchange": "TSX", "currency": "CAD"},
    {"symbol": "RWE.DE", "name": "RWE", "assetClass": "equity", "exchange": "XETRA", "currency": "EUR"},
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
