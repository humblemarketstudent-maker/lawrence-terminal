"""Trading currency follows the listing, not a USD default."""

import subprocess
from pathlib import Path

from app.services.yahoo_public import quote_from_chart
from app.symbols import ASIA_INDEX_SYMBOLS, currency_for


def test_suffixes_on_the_book_are_not_labeled_usd():
    assert currency_for("600519.SS") == "CNY"
    assert currency_for("601288.SS") == "CNY"
    assert currency_for("300750.SZ") == "CNY"
    assert currency_for("RELIANCE.NS") == "INR"
    assert currency_for("NSE.BO") == "INR"
    assert currency_for("005930.KS") == "KRW"
    assert currency_for("000660.KQ") == "KRW"
    assert currency_for("RY.TO") == "CAD"
    assert currency_for("NESN.SW") == "CHF"
    assert currency_for("BHP.AX") == "AUD"
    assert currency_for("2330.TW") == "TWD"
    assert currency_for("7203.T") == "JPY"
    assert currency_for("HSBA.L") == "GBP"
    assert currency_for("0700.HK") == "HKD"
    assert currency_for("AAPL") == "USD"
    assert currency_for("ENR.F") == "EUR"
    assert currency_for("PETR4.SA") == "BRL"
    assert currency_for("NOVO-B.CO") == "DKK"
    assert currency_for("EQNR.OL") == "NOK"
    assert currency_for("2222.SR") == "SAR"
    assert currency_for("D05.SI") == "SGD"
    assert currency_for("INVE-B.ST") == "SEK"
    assert currency_for("EMIRATESNBD.AE") == "AED"
    assert currency_for("DELTA.BK") == "THB"
    assert currency_for("VIC.VN") == "VND"
    assert currency_for("GMEXICOB.MX") == "MXN"
    assert currency_for("PSEI.PS") == "PHP"


def test_london_chart_pence_is_quoted_as_gbp():
    assert currency_for("HSBA.L", "GBp") == "GBP"
    quote = quote_from_chart(
        "HSBA.L",
        {
            "meta": {
                "currency": "GBp",
                "shortName": "HSBC",
                "exchangeName": "LSE",
                "instrumentType": "EQUITY",
                "regularMarketPrice": 1224.2,
                "regularMarketTime": 10**10,
            },
            "indicators": {"quote": [{"close": [1200.0, 1224.2]}]},
        },
    )
    assert quote is not None
    assert quote.currency == "GBP"


def test_chart_meta_currency_is_kept_for_a_shanghai_listing():
    quote = quote_from_chart(
        "600519.SS",
        {
            "meta": {
                "currency": "CNY",
                "shortName": "Moutai",
                "exchangeName": "SHH",
                "instrumentType": "EQUITY",
                "regularMarketPrice": 1539.8,
                "regularMarketTime": 10**10,
            },
            "indicators": {"quote": [{"close": [1500.0, 1539.8]}]},
        },
    )
    assert quote is not None
    assert quote.currency == "CNY"


def test_breadth_skips_asia_indices_that_are_not_marked_as_indexes():
    names = ("000001.SS", "399001.SZ", "399006.SZ", "000688.SS", "000905.SS", "HSTECH.HK", "PSEI.PS", "ASEAN40.FGI")
    for symbol in names:
        assert symbol in ASIA_INDEX_SYMBOLS
    root = Path(__file__).resolve().parents[2]
    result = subprocess.run(
        ["node", "--experimental-strip-types", "--test", "src/lib/breadth.test.ts"],
        cwd=root / "frontend",
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr
