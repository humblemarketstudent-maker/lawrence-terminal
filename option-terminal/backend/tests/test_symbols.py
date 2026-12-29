from app.numbers import parse_int, parse_number
from app.symbols import book_ids, expected_contracts, resolve


def test_book_has_exactly_eight_underlyings():
    assert book_ids() == ["HSI", "HSCEI", "HSTECH", "0700.HK", "9988.HK", "1810.HK", "3690.HK", "0005.HK"]


def test_ibkr_contract_ids_match_the_requested_book():
    assert expected_contracts() == [
        {"id": "HSI", "conid": 1328298, "exchange": "HKFE", "symbol": "HSI"},
        {"id": "HSCEI", "conid": 26792275, "exchange": "HKFE", "symbol": "HHI"},
        {"id": "HSTECH", "conid": 439670885, "exchange": "HKFE", "symbol": "HSTECH"},
        {"id": "0700.HK", "conid": 152791428, "exchange": "SEHK", "symbol": "700"},
        {"id": "9988.HK", "conid": 391638829, "exchange": "SEHK", "symbol": "9988"},
        {"id": "1810.HK", "conid": 323608988, "exchange": "SEHK", "symbol": "1810"},
        {"id": "3690.HK", "conid": 332623976, "exchange": "SEHK", "symbol": "3690"},
        {"id": "0005.HK", "conid": 1616390, "exchange": "SEHK", "symbol": "5"},
    ]


def test_bare_hong_kong_codes_resolve():
    assert resolve("700").id == "0700.HK"
    assert resolve("9988").id == "9988.HK"
    assert resolve("1810").id == "1810.HK"
    assert resolve("3690").id == "3690.HK"
    assert resolve("5").id == "0005.HK"
    assert resolve("0005").id == "0005.HK"
    assert resolve("0700.HK").id == "0700.HK"
    assert resolve("5 HK").id == "0005.HK"


def test_index_aliases_resolve():
    assert resolve("HSI").id == "HSI"
    assert resolve("^HSI").id == "HSI"
    assert resolve("HSCEI").id == "HSCEI"
    assert resolve("HHI").id == "HSCEI"
    assert resolve("HSTECH").id == "HSTECH"
    assert resolve("HTI").id == "HSTECH"


def test_unknown_codes_do_not_resolve():
    assert resolve("AAPL") is None
    assert resolve("SPY") is None
    assert resolve("") is None


def test_blank_feed_values_stay_missing():
    assert parse_number("") is None
    assert parse_number("-") is None
    assert parse_number("—") is None
    assert parse_number("21,600") == 21600
    assert parse_int("1,053") == 1053
    assert parse_number("0.02") == 0.02
