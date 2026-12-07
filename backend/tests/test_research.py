"""DVD, EE, and ANR read public Yahoo fields and leave gaps blank."""

from datetime import date, datetime, timedelta, timezone

from fastapi.testclient import TestClient

from app.services.research import build_research


def test_build_research_uses_only_supplied_fields():
    board = build_research(
        "AAPL",
        info={
            "currency": "USD",
            "trailingAnnualDividendYield": 0.003056,
            "dividendRate": 1.08,
            "lastDividendValue": 0.27,
            "exDividendDate": 1794441600,
            "recommendationKey": "buy",
            "recommendationMean": 2.15909,
            "numberOfAnalystOpinions": 38,
        },
        dividends=[("2026-08-10", 0.27), ("2026-11-12", 0.27)],
        calendar={"Dividend Date": date(2026, 11, 16), "Earnings Date": [date(2027, 1, 28)]},
        earnings=[
            {
                "when": datetime(2027, 1, 28, 16, 0, tzinfo=timezone(timedelta(hours=-5))),
                "epsEstimate": 2.91,
                "epsActual": None,
                "surprisePct": None,
            },
            {"when": date(2026, 11, 2), "epsEstimate": 1.98, "epsActual": 2.10, "surprisePct": 5.80},
        ],
        eps_estimates={"0q": {"avg": 2.91, "low": 2.83, "high": 3.18, "numberOfAnalysts": 25, "growth": 0.0253}},
        revenue_estimates={"0q": {"avg": 156429989490, "numberOfAnalysts": 23}},
        ratings=[{"period": "0m", "strongBuy": 6, "buy": 20, "hold": 12, "sell": 3, "strongSell": 3}],
        targets={"low": 250.0, "high": 425.0, "mean": 347.36, "median": 356.5},
        today=date(2026, 12, 7),
    )
    dividends = board.dividends
    assert abs((dividends.yieldPct or 0) - 0.3056) < 1e-3
    assert dividends.annualRate == 1.08
    assert dividends.lastAmount == 0.27
    assert dividends.payDate == "2026-11-16"
    assert [row.exDate for row in dividends.history] == ["2026-11-12", "2026-08-10"]
    earnings = board.earnings
    assert earnings.nextDate == "2027-01-28"
    assert earnings.nextTime == "2027-01-29 05:00 HKT"
    assert earnings.nextSourceTime == "16:00 UTC-5"
    assert earnings.estimates[0].label == "Current quarter"
    assert earnings.estimates[0].epsAvg == 2.91
    assert earnings.estimates[0].revenueAvg == 156429989490
    assert abs((earnings.estimates[0].growthPct or 0) - 2.53) < 1e-6
    assert earnings.surprises[0].epsActual == 2.10
    assert earnings.surprises[0].surprisePct == 5.80
    analyst = board.analyst
    assert analyst.consensus == "BUY"
    assert analyst.analysts == 38
    assert analyst.targetMedian == 356.5
    assert analyst.ratings[0].strongBuy == 6
    assert analyst.ratings[0].label == "Current"


def test_missing_research_fields_stay_blank():
    board = build_research("MSFT", today=date(2026, 12, 7))
    assert board.dividends.yieldPct is None
    assert board.dividends.lastExDate is None
    assert board.dividends.history == []
    assert board.earnings.nextDate is None
    assert board.earnings.estimates == []
    assert board.earnings.surprises == []
    assert board.analyst.consensus is None
    assert board.analyst.targetMean is None
    assert board.analyst.ratings == []


def test_research_route_does_not_invent_numbers_when_live_is_off():
    from app.main import app

    with TestClient(app) as client:
        response = client.get("/api/research/AAPL")
        assert response.status_code == 200
        body = response.json()["data"]
        assert body["dividends"]["yieldPct"] is None
        assert body["dividends"]["history"] == []
        assert body["earnings"]["nextDate"] is None
        assert body["analyst"]["consensus"] is None
        assert client.get("/api/filings/AAPL").status_code == 404
        assert client.get("/api/wei").status_code == 404
