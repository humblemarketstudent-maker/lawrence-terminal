"""Upcoming US jobs and CPI dates follow the BLS schedule, including holiday shifts."""

from datetime import date, datetime, timezone

from app.services.macro import build_eco, cpi_release_date, nfp_release_date


def _freeze(monkeypatch, year: int, month: int, day: int) -> None:
    frozen = datetime(year, month, day, 12, 0, tzinfo=timezone.utc)
    monkeypatch.setattr("app.services.macro.utcnow", lambda: frozen)


def test_january_2027_jobs_and_cpi_match_the_bls_schedule(monkeypatch):
    _freeze(monkeypatch, 2026, 12, 29)
    board = build_eco({}, sample_macro=True)
    by_id = {event.id: event for event in board.events}

    assert by_id["nfp-next"].date == "2027-01-08"
    assert by_id["cpi-next"].date == "2027-01-13"
    assert by_id["nfp-next"].date != "2027-01-01"
    assert by_id["cpi-next"].date != "2027-01-12"
    assert "BLS schedule" in board.note


def test_other_desk_calendar_dates_stay_on_the_prior_rules(monkeypatch):
    _freeze(monkeypatch, 2026, 12, 29)
    board = build_eco({}, sample_macro=True)
    by_id = {event.id: event for event in board.events}

    assert by_id["nfp-last"].date == "2026-12-04"
    assert by_id["un-last"].date == "2026-12-04"
    assert by_id["cpi-last"].date == "2026-12-14"
    assert by_id["ff-last"].date == "2026-12-16"
    assert by_id["pmi-next"].date == "2027-01-01"
    assert by_id["fomc-next"].date == "2027-01-20"
    assert by_id["ecb-next"].date == "2027-01-18"


def test_published_bls_release_tables_cover_2027():
    assert nfp_release_date(2027, 1) == date(2027, 1, 8)
    assert cpi_release_date(2027, 1) == date(2027, 1, 13)
    assert nfp_release_date(2027, 10) == date(2027, 10, 8)
    assert cpi_release_date(2027, 2) == date(2027, 2, 11)


def test_jobs_fallback_skips_new_years_day_when_the_table_has_no_row():
    # 2028 is outside the published table. December 2027 reference week ends
    # Saturday 18 December, so the third Friday is 7 January 2028.
    assert nfp_release_date(2028, 1) == date(2028, 1, 7)
    # First Friday of January 2027 is New Year's Day; the fallback must not use it.
    assert nfp_release_date(2027, 1) != date(2027, 1, 1)
