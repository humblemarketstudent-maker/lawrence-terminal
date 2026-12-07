"""CMD, CB, and COT parsers stay on the public file and leave gaps blank."""

from datetime import date, datetime, timezone

from fastapi.testclient import TestClient

from app.services.central_banks import (
    parse_bok_meetings,
    parse_bok_series,
    parse_boj_calendar,
    parse_ecb_calendar,
    parse_ecb_rates,
    parse_fed_statement,
    parse_fomc_calendar,
    parse_lpr_article,
    parse_mas_calendar,
    parse_mas_statement,
    parse_rba_cash,
    parse_rba_schedule,
    sydney_release_hkt,
)
from app.services.commodities import commodity_from_chart
from app.services.cot import board_from_files, records_from_text
from app.services.cot_columns import DISAGG_FIELDS, TFF_FIELDS


def test_future_quote_uses_the_chart_and_rejects_a_stale_alt_symbol():
    now = datetime(2026, 12, 7, tzinfo=timezone.utc)
    traded = int(datetime(2026, 12, 7, 12, tzinfo=timezone.utc).timestamp())
    result = {
        "meta": {
            "instrumentType": "FUTURE",
            "shortName": "Crude Oil Jan 27",
            "fullExchangeName": "NY Mercantile",
            "currency": "USD",
            "regularMarketPrice": 84.67,
            "regularMarketTime": traded,
            "regularMarketDayHigh": 84.85,
            "regularMarketDayLow": 82.83,
            "regularMarketVolume": 29580,
            "fulldayChange": 1.52,
        },
        "indicators": {"quote": [{"close": [83.15, 84.67]}]},
    }
    quote = commodity_from_chart("WTI", "CL=F", result, now=now)
    assert quote.status == "ok"
    assert quote.contract == "Crude Oil Jan 27"
    assert quote.price == 84.67
    assert quote.previousClose == 83.15
    assert abs(quote.change - 1.52) < 1e-9
    assert quote.dayHigh == 84.85
    assert quote.dayLow == 82.83
    stale = {
        "meta": {
            "instrumentType": "ALTSYMBOL",
            "regularMarketPrice": 161.91,
            "regularMarketTime": 1628647552,
        }
    }
    rejected = commodity_from_chart("Iron ore", "TIO=F", stale, now=now)
    assert rejected.status == "unavailable"
    assert rejected.price is None


def test_fomc_calendar_and_statement_do_not_invent_a_rate():
    html = """
    <div class="panel panel-default">
      <div class="panel-heading"><h4><a>2026 FOMC Meetings</a></h4></div>
      <div class="row fomc-meeting">
        <div class="fomc-meeting__month"><strong>October</strong></div>
        <div class="fomc-meeting__date">27-28</div>
        <a href="/newsevents/pressreleases/monetary20261028a.htm">HTML</a>
      </div>
      <div class="row fomc-meeting">
        <div class="fomc-meeting__month"><strong>December</strong></div>
        <div class="fomc-meeting__date">8-9*</div>
      </div>
      <div class="row fomc-meeting">
        <div class="fomc-meeting__month"><strong>August</strong></div>
        <div class="fomc-meeting__date">22 (notation vote)</div>
      </div>
    </div>
    """
    window, path = parse_fomc_calendar(html, date(2026, 12, 7))
    assert window == (date(2026, 12, 8), date(2026, 12, 9))
    assert path.endswith("monetary20261028a.htm")
    statement = "<p>The Committee decided to maintain the target range for the federal funds rate at 3-3/4 to 4 percent.</p>"
    assert parse_fed_statement(statement) == (3.75, 4.0)
    assert parse_fed_statement("<p>No range in this note.</p>") is None


def test_ecb_rba_pboc_boj_bok_and_mas_parsers():
    rates = """
    <table><tr>
      <td>2026</td><td>16 Sep.</td><td>2.50</td><td>2.65</td><td>-</td><td>2.90</td>
    </tr></table>
    """
    assert parse_ecb_rates(rates)[:3] == (2.5, 2.65, 2.9)
    calendar = """
    <dl>
      <dt>16/12/2026</dt><dd>Governing Council monetary policy meeting (Day 1)</dd>
      <dt>17/12/2026</dt><dd>Governing Council monetary policy meeting (Day 2), followed by press conference</dd>
      <dt>03/02/2027</dt><dd>monetary policy meeting (Day 2)</dd>
    </dl>
    """
    assert parse_ecb_calendar(calendar, date(2026, 12, 7)) == date(2026, 12, 17)

    cash = """
    <p>A media release is issued at 2.30 pm after each Monetary Policy Board meeting.</p>
    <table><tbody>
      <tr><th>4 Nov 2026</th><td>+0.25</td><td>4.85</td></tr>
    </tbody></table>
    """
    assert parse_rba_cash(cash)[:2] == (4.85, "4 Nov 2026")
    schedule = """
    <table><caption>Board meeting schedule 2026</caption>
      <tr><th>December</th><td>7–8 December</td><td></td></tr>
    </table>
    <table><caption>Board meeting schedule 2027</caption>
      <tr><th>February</th><td>8–9 February</td><td>24 February</td></tr>
    </table>
    """
    assert parse_rba_schedule(schedule, date(2026, 12, 7)) == (date(2026, 12, 7), date(2026, 12, 8))
    assert sydney_release_hkt(date(2026, 12, 8), 14, 30) == "8 Dec 2026 11:30 HKT"

    article = "2026年11月20日贷款市场报价利率（LPR）为：1年期LPR为3.0%，5年期以上LPR为3.5%。"
    assert parse_lpr_article(article) == (date(2026, 11, 20), 3.0, 3.5)

    boj = """
    <h2>2026</h2>
    <table><tr><td>Dec. 17 (Thurs.), 18 (Fri.)</td><td>-</td></tr></table>
    """
    assert parse_boj_calendar(boj, date(2026, 12, 7)) == (date(2026, 12, 17), date(2026, 12, 18))

    bok = 'var chartObj2_s = [["2026/11/26", 3.25],["2026/12/07", 3.25]];'
    assert parse_bok_series(bok)[:2] == (date(2026, 12, 7), 3.25)
    meetings = '<h3>2026년</h3><th scope="row">11월 26일(목)</th><th scope="row">01월 15일(목)</th>'
    assert parse_bok_meetings(meetings) == [date(2026, 11, 26), date(2026, 1, 15)]

    statement = """
    <span>Published Date: 14 October 2026</span>
    <p>11. MAS will therefore maintain the rate of appreciation of the policy band.</p>
    """
    published, decision = parse_mas_statement(statement)
    assert published == "14 Oct 2026"
    assert "maintain the rate of appreciation" in decision
    mas_cal = """
    <div class="mas-calendar__item">
      <a class="mas-calendar__title-text">Monetary Policy Statement</a>
      <div class="mas-calendar__date-text">NLT 29 Jan 2027</div>
      <div class="mas-calendar__date-desc">Statement for Jan 2027</div>
    </div>
    """
    assert parse_mas_calendar(mas_cal)[0] == "NLT 29 Jan 2027"


def test_cot_net_is_long_minus_short_and_a_short_row_is_refused():
    fields = list(TFF_FIELDS)
    row = [""] * len(fields)

    def put(name: str, value: str) -> None:
        row[fields.index(name)] = value

    put("Market_and_Exchange_Names", "EURO FX - CHICAGO MERCANTILE EXCHANGE")
    put("Report_Date_as_YYYY-MM-DD", "2026-12-01")
    put("Open_Interest_All", "1000")
    put("Lev_Money_Positions_Long_All", "40")
    put("Lev_Money_Positions_Short_All", "15")
    put("Lev_Money_Positions_Spread_All", "5")
    put("Change_in_Lev_Money_Long_All", "4")
    put("Change_in_Lev_Money_Short_All", "1")
    board = board_from_files(",".join(row) + "\n", None)
    eur = next(item for item in board.rows if item.id == "eur")
    assert eur.status == "ok"
    assert eur.net == 25
    assert eur.netChange == 3
    assert eur.spread == 5
    assert eur.openInterest == 1000
    assert eur.reportDate == "2026-12-01"
    assert eur.category == "Leveraged funds"
    missing = next(item for item in board.rows if item.id == "jpy")
    assert missing.status == "unavailable"
    assert missing.net is None
    copper = next(item for item in board.rows if item.id == "copper")
    assert copper.status == "unavailable"
    assert copper.net is None
    assert records_from_text("too,short\n", TFF_FIELDS) is None
    assert len(TFF_FIELDS) == 87
    assert len(DISAGG_FIELDS) == 191
    assert "M_Money_Positions_Long_All" in DISAGG_FIELDS


def test_market_endpoints_leave_numbers_blank_when_live_is_off():
    from app.main import app

    with TestClient(app) as client:
        cmd = client.get("/api/cmd")
        cb = client.get("/api/cb")
        cot = client.get("/api/cot")
    assert cmd.status_code == 200
    assert cb.status_code == 200
    assert cot.status_code == 200
    symbols = [row["symbol"] for row in cmd.json()["data"]["rows"]]
    assert symbols == ["CL=F", "BZ=F", "GC=F", "HG=F"]
    assert all(row["price"] is None and row["status"] == "unavailable" for row in cmd.json()["data"]["rows"])
    assert "Iron ore" not in cmd.json()["data"]["note"] or "omitted" in cmd.json()["data"]["note"]
    banks = [row["id"] for row in cb.json()["data"]["rows"]]
    assert banks == ["fed", "ecb", "boj", "pboc", "rba", "rbnz", "bok", "mas"]
    assert all(row["rateText"] is None and row["nextDecision"] is None for row in cb.json()["data"]["rows"])
    assert all(row["net"] is None and row["openInterest"] is None for row in cot.json()["data"]["rows"])
    assert cot.json()["data"]["reportDate"] is None
