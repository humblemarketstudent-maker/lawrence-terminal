"""Asia options-underlying watchlist symbols."""

from app.symbols import ASIA_OPTION_UNDERLYINGS, DEFAULT_WATCHLIST, normalize_symbol


def test_asia_option_underlyings_use_existing_cash_symbols():
    assert ASIA_OPTION_UNDERLYINGS == (
        "^HSI",
        "^HSCE",
        "HSTECH.HK",
        "0700.HK",
        "9988.HK",
        "1810.HK",
        "3690.HK",
        "0005.HK",
    )
    assert normalize_symbol("700") == "0700.HK"
    assert normalize_symbol("9988") == "9988.HK"
    assert normalize_symbol("1810") == "1810.HK"
    assert normalize_symbol("3690") == "3690.HK"
    assert normalize_symbol("5") == "0005.HK"
    assert "^HSI" in DEFAULT_WATCHLIST
    assert "^HSCE" in DEFAULT_WATCHLIST
    assert "HSTECH.HK" in DEFAULT_WATCHLIST
    assert "0005.HK" not in DEFAULT_WATCHLIST
    assert len(DEFAULT_WATCHLIST) == 511
