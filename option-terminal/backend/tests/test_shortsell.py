from app.hkex import _scaled
from app.shortsell import parse_dayquot_shortsell, parse_hkex_report, parse_sfc_csv


HKEX_SAMPLE = """
          Short Selling Turnover (Main Board) up to day close today
          SHORTSELL REPORT   TRADING DATE : 28 DEC 2026 (MONDAY)

                                          Turnover
  CODE   NAME OF STOCK               (SH)            ($)

      5  HSBC HOLDINGS          4,741,600    587,473,240
    700  TENCENT                3,995,800  1,409,854,760
   1810  XIAOMI-W              59,115,200  1,425,152,692
   3690  MEITUAN-W              4,994,200    348,352,140
   9988  BABA-W                13,789,000  1,128,629,125
"""

SFC_SAMPLE = """Date,Stock Code,Stock Name,Aggregated Reportable Short Positions (Shares),Aggregated Reportable Short Positions (HK$)
18/12/2026,5,HSBC HOLDINGS,100474324,11936349691
18/12/2026,700,TENCENT,69126687,23572200267
18/12/2026,1810,XIAOMI-W,1060417583,25683313860
18/12/2026,3690,MEITUAN-W,164230342,11060913534
18/12/2026,9988,BABA-W,245346471,19983470063
"""


def test_hkex_daily_report_keeps_date_and_stock_rows():
    parsed = parse_hkex_report(HKEX_SAMPLE, "day close", "https://example.test/ashtmain.htm")
    assert parsed["tradingDate"] == "2026-12-28"
    assert parsed["session"] == "day close"
    assert parsed["rows"]["5"]["shares"] == 4741600
    assert parsed["rows"]["700"]["turnover"] == 1409854760
    assert parsed["rows"]["9988"]["name"] == "BABA-W"
    assert "1" not in parsed["rows"]


def test_hkex_turnover_units_are_expanded():
    assert _scaled("5.53", "B") == 5_530_000_000
    assert _scaled("15.69", "M") == 15_690_000
    assert _scaled("", "B") is None


DAYQUOT_SAMPLE = """
28/12/2026
<a name = "short_selling">SHORT SELLING TURNOVER - DAILY REPORT</a>
      5 HSBC HOLDINGS         4,741,600         587,473,240      11,960,943       1,481,179,589
    700 TENCENT               3,995,800       1,409,854,760      15,691,431       5,533,784,527
   1810 XIAOMI-W             59,115,200       1,425,152,692     153,755,747       3,707,419,000
   3690 MEITUAN-W             4,994,200         348,352,140      21,450,435       1,495,784,000
   9988 BABA-W               13,789,000       1,128,629,125      49,841,738       4,075,273,000
<a name = "adj_short">PREVIOUS DAY'S ADJUSTED SHORT SELLING TURNOVER</a>
    700 TENCENT               1,000,000         100,000,000      2,000,000         200,000,000
"""


def test_dayquot_shortsell_keeps_published_date_and_ignores_adjusted_section():
    parsed = parse_dayquot_shortsell(
        DAYQUOT_SAMPLE,
        "https://www.hkex.com.hk/eng/stat/smstat/dayquot/d261228e.htm",
    )
    assert parsed["tradingDate"] == "2026-12-28"
    assert parsed["session"] == "day close"
    assert parsed["rows"]["700"]["shares"] == 3995800
    assert parsed["rows"]["700"]["turnover"] == 1409854760
    assert parsed["rows"]["5"]["turnover"] == 587473240
    assert parsed["rows"]["9988"]["name"] == "BABA-W"


def test_empty_today_page_has_no_shortsell_rows():
    parsed = parse_hkex_report(
        "Short Selling Turnover (Main Board) up to day close today will be available after day close.",
        "day close",
        "https://example.test/ashtmain.htm",
    )
    assert parsed["tradingDate"] is None
    assert parsed["rows"] == {}


def test_sfc_weekly_csv_keeps_report_date():
    parsed = parse_sfc_csv(SFC_SAMPLE, "https://example.test/sfc.csv")
    assert parsed["reportDate"] == "2026-12-18"
    assert parsed["rows"]["5"]["shares"] == 100474324
    assert parsed["rows"]["1810"]["valueHkd"] == 25683313860
    assert parsed["rows"]["3690"]["date"] == "2026-12-18"
