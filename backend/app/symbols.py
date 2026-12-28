"""Ticker normalization, peer maps, and the local symbol catalog."""

from __future__ import annotations

import re

DEFAULT_WATCHLIST = [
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
    {"symbol": "207940.KS", "name": "Samsung Biologics", "assetClass": "equity", "exchange": "KRX", "currency": "KRW"},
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
    {"symbol": "^RUT", "name": "Russell 2000", "assetClass": "index", "exchange": "INDEX", "currency": "USD"},
    {"symbol": "^GSPTSE", "name": "S&P/TSX Composite", "assetClass": "index", "exchange": "INDEX", "currency": "CAD"},
    {"symbol": "^BVSP", "name": "Bovespa", "assetClass": "index", "exchange": "INDEX", "currency": "BRL"},
    {"symbol": "^MXX", "name": "S&P/BMV IPC", "assetClass": "index", "exchange": "INDEX", "currency": "MXN"},
    {"symbol": "^FCHI", "name": "CAC 40", "assetClass": "index", "exchange": "INDEX", "currency": "EUR"},
    {"symbol": "^AEX", "name": "AEX", "assetClass": "index", "exchange": "INDEX", "currency": "EUR"},
    {"symbol": "^SSMI", "name": "SMI", "assetClass": "index", "exchange": "INDEX", "currency": "CHF"},
    {"symbol": "^IBEX", "name": "IBEX 35", "assetClass": "index", "exchange": "INDEX", "currency": "EUR"},
    {"symbol": "^HSCE", "name": "Hang Seng China Enterprises", "assetClass": "index", "exchange": "INDEX", "currency": "HKD"},
    {"symbol": "HSTECH.HK", "name": "Hang Seng TECH", "assetClass": "index", "exchange": "INDEX", "currency": "HKD"},
    {"symbol": "^TWII", "name": "TWSE", "assetClass": "index", "exchange": "INDEX", "currency": "TWD"},
    {"symbol": "000001.SS", "name": "Shanghai Composite", "assetClass": "index", "exchange": "INDEX", "currency": "CNY"},
    {"symbol": "399001.SZ", "name": "Shenzhen Component", "assetClass": "index", "exchange": "INDEX", "currency": "CNY"},
    {"symbol": "399006.SZ", "name": "ChiNext", "assetClass": "index", "exchange": "INDEX", "currency": "CNY"},
    {"symbol": "^STI", "name": "Straits Times", "assetClass": "index", "exchange": "INDEX", "currency": "SGD"},
    {"symbol": "^NSEI", "name": "Nifty 50", "assetClass": "index", "exchange": "INDEX", "currency": "INR"},
    {"symbol": "^BSESN", "name": "BSE Sensex", "assetClass": "index", "exchange": "INDEX", "currency": "INR"},
    {"symbol": "^JKSE", "name": "Jakarta Composite", "assetClass": "index", "exchange": "INDEX", "currency": "IDR"},
    {"symbol": "^KLSE", "name": "FTSE Bursa Malaysia KLCI", "assetClass": "index", "exchange": "INDEX", "currency": "MYR"},
    {"symbol": "PSEI.PS", "name": "PSEi", "assetClass": "index", "exchange": "INDEX", "currency": "PHP"},
    {"symbol": "^SET.BK", "name": "SET", "assetClass": "index", "exchange": "INDEX", "currency": "THB"},
    {"symbol": "^NZ50", "name": "S&P/NZX 50", "assetClass": "index", "exchange": "INDEX", "currency": "NZD"},
    {"symbol": "^AORD", "name": "All Ordinaries", "assetClass": "index", "exchange": "INDEX", "currency": "AUD"},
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


# Chart meta uses these for prices quoted in minor units. The trading currency is the major.
_MINOR_CURRENCY = {"GBp": "GBP", "GBX": "GBP", "ZAc": "ZAR", "ILA": "ILS"}

# Exchange suffix -> trading currency. Used when chart meta does not name one.
_SUFFIX_CURRENCY = {
    "HK": "HKD",
    "T": "JPY",
    "L": "GBP",
    "DE": "EUR",
    "PA": "EUR",
    "AS": "EUR",
    "BR": "EUR",
    "MI": "EUR",
    "MC": "EUR",
    "HE": "EUR",
    "VI": "EUR",
    "F": "EUR",
    "SS": "CNY",
    "SZ": "CNY",
    "NS": "INR",
    "BO": "INR",
    "TO": "CAD",
    "SW": "CHF",
    "AX": "AUD",
    "TW": "TWD",
    "KS": "KRW",
    "KQ": "KRW",
    "SR": "SAR",
    "SI": "SGD",
    "ST": "SEK",
    "CO": "DKK",
    "OL": "NOK",
    "SA": "BRL",
    "MX": "MXN",
    "AE": "AED",
    "BK": "THB",
    "VN": "VND",
    "PS": "PHP",
}


def currency_for(symbol: str, hinted: str | None = None) -> str:
    """Trading currency. Catalog, then chart meta, then the exchange suffix.

    `GBp` from a London chart is pence, not a second currency. The quote is GBP.
    """
    if symbol in RATE_SYMBOLS:
        return "USD"
    row = catalog_row(symbol)
    if row:
        return row["currency"]
    if hinted in _MINOR_CURRENCY:
        hinted = _MINOR_CURRENCY[hinted]
    if hinted and hinted not in {"", "None"}:
        return hinted
    suffix = symbol.rsplit(".", 1)[-1] if "." in symbol else ""
    return _SUFFIX_CURRENCY.get(suffix, "USD")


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


# Suffix -> Bloomberg exchange code for cash listings on the book.
_SUFFIX_EXCHANGE = {
    "HK": "HK",
    "L": "LN",
    "AS": "NA",
    "DE": "GR",
    "PA": "FP",
    "T": "JP",
    "SS": "CG",
    "SZ": "CS",
    "NS": "IN",
    "BO": "IB",
    "TO": "CT",
    "SW": "SE",
    "AX": "AU",
    "TW": "TT",
    "KS": "KP",
    "KQ": "KQ",
    "MI": "IM",
    "SR": "AB",
    "MC": "SM",
    "SI": "SP",
    "ST": "SS",
    "BR": "BB",
    "SA": "BS",
    "MX": "MM",
    "CO": "DC",
    "F": "GF",
    "OL": "NO",
    "VN": "VN",
    "AE": "DH",
    "BK": "TB",
    "VI": "AV",
    "HE": "FH",
}


def bloomberg_label(symbol: str) -> str:
    asset = classify(symbol)
    if symbol in set(ASIA_INDEX_SYMBOLS) or symbol.startswith("^") or asset == "index":
        core = symbol[1:] if symbol.startswith("^") else symbol
        return f"{core} Index"
    if symbol.endswith("=X"):
        return f"{symbol[:-2]} Curncy"
    if symbol.endswith("=F"):
        return f"{symbol[:-2]} Comdty"
    if symbol.endswith("-USD"):
        return f"{symbol[:-4]} Curncy"
    if asset in {"fx", "future", "crypto", "rate", "commodity"}:
        return f"{symbol} {asset.upper()}"
    if "." in symbol:
        root, suffix = symbol.rsplit(".", 1)
        code = _SUFFIX_EXCHANGE.get(suffix)
        if code:
            if suffix == "HK":
                root = root.lstrip("0") or "0"
            return f"{root} {code}"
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
