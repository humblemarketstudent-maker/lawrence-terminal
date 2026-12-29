"""The eight Option Terminal underlyings and bare-code resolution."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Underlying:
    id: str
    kind: str  # "index" | "stock"
    name: str
    short_name: str
    display: str
    yahoo: str
    hkex_code: str | None
    hkex_ric: str | None
    ats: str
    aliases: tuple[str, ...]
    conid: int
    ib_symbol: str
    ib_exchange: str
    ib_sec_type: str
    ib_opt_symbol: str
    monthly_class: str
    weekly_class: str


BOOK: tuple[Underlying, ...] = (
    Underlying(
        id="HSI",
        kind="index",
        name="Hang Seng Index",
        short_name="HSI",
        display="HSI",
        yahoo="^HSI",
        hkex_code=None,
        hkex_ric=".HSI",
        ats="HSI",
        aliases=("HSI", "^HSI", "HANG SENG", "HANG SENG INDEX", "HSI INDEX"),
        conid=1328298,
        ib_symbol="HSI",
        ib_exchange="HKFE",
        ib_sec_type="IND",
        ib_opt_symbol="HSI",
        monthly_class="HSI",
        weekly_class="HSIW",
    ),
    Underlying(
        id="HSCEI",
        kind="index",
        name="Hang Seng China Enterprises Index",
        short_name="HSCEI",
        display="HSCEI",
        yahoo="^HSCE",
        hkex_code=None,
        hkex_ric=".HSCE",
        ats="HHI",
        aliases=("HSCEI", "HSCE", "^HSCE", "HHI", "H SHARES", "H-SHARES", "HSCEI INDEX"),
        conid=26792275,
        ib_symbol="HHI",
        ib_exchange="HKFE",
        ib_sec_type="IND",
        ib_opt_symbol="HHI",
        monthly_class="HHI",
        weekly_class="HHIW",
    ),
    Underlying(
        id="HSTECH",
        kind="index",
        name="Hang Seng TECH Index",
        short_name="HSTECH",
        display="HSTECH",
        yahoo="HSTECH.HK",
        hkex_code=None,
        hkex_ric=".HSTECH",
        ats="HTI",
        aliases=("HSTECH", "HSTECH.HK", "^HSTECH", "HTI", "HANG SENG TECH", "TECH INDEX"),
        conid=439670885,
        ib_symbol="HSTECH",
        ib_exchange="HKFE",
        ib_sec_type="IND",
        ib_opt_symbol="HSTECH",
        monthly_class="HTI",
        weekly_class="HTIW",
    ),
    Underlying(
        id="0700.HK",
        kind="stock",
        name="Tencent Holdings",
        short_name="Tencent",
        display="0700.HK",
        yahoo="0700.HK",
        hkex_code="700",
        hkex_ric=None,
        ats="TCH",
        aliases=("700", "0700", "00700", "0700.HK", "700.HK", "00700.HK", "TCH", "TENCENT", "700 HK"),
        conid=152791428,
        ib_symbol="700",
        ib_exchange="SEHK",
        ib_sec_type="STK",
        ib_opt_symbol="700",
        monthly_class="TCH",
        weekly_class="TCHW",
    ),
    Underlying(
        id="9988.HK",
        kind="stock",
        name="Alibaba Group",
        short_name="Alibaba",
        display="9988.HK",
        yahoo="9988.HK",
        hkex_code="9988",
        hkex_ric=None,
        ats="ALB",
        aliases=("9988", "09988", "9988.HK", "09988.HK", "ALB", "ALIBABA", "BABA", "9988 HK"),
        conid=391638829,
        ib_symbol="9988",
        ib_exchange="SEHK",
        ib_sec_type="STK",
        ib_opt_symbol="9988",
        monthly_class="ALB",
        weekly_class="ALBW",
    ),
    Underlying(
        id="1810.HK",
        kind="stock",
        name="Xiaomi Corporation",
        short_name="Xiaomi",
        display="1810.HK",
        yahoo="1810.HK",
        hkex_code="1810",
        hkex_ric=None,
        ats="MIU",
        aliases=("1810", "01810", "1810.HK", "01810.HK", "MIU", "XIAOMI", "1810 HK"),
        conid=323608988,
        ib_symbol="1810",
        ib_exchange="SEHK",
        ib_sec_type="STK",
        ib_opt_symbol="1810",
        monthly_class="MIU",
        weekly_class="MIUW",
    ),
    Underlying(
        id="3690.HK",
        kind="stock",
        name="Meituan",
        short_name="Meituan",
        display="3690.HK",
        yahoo="3690.HK",
        hkex_code="3690",
        hkex_ric=None,
        ats="MET",
        aliases=("3690", "03690", "3690.HK", "03690.HK", "MET", "MEITUAN", "3690 HK"),
        conid=332623976,
        ib_symbol="3690",
        ib_exchange="SEHK",
        ib_sec_type="STK",
        ib_opt_symbol="3690",
        monthly_class="MET",
        weekly_class="METW",
    ),
    Underlying(
        id="0005.HK",
        kind="stock",
        name="HSBC Holdings",
        short_name="HSBC",
        display="0005.HK",
        yahoo="0005.HK",
        hkex_code="5",
        hkex_ric=None,
        ats="HKB",
        aliases=("5", "05", "005", "0005", "00005", "5.HK", "05.HK", "0005.HK", "00005.HK", "HKB", "HSBC", "5 HK"),
        conid=1616390,
        ib_symbol="5",
        ib_exchange="SEHK",
        ib_sec_type="STK",
        ib_opt_symbol="5",
        monthly_class="HKB",
        weekly_class="HKBW",
    ),
)

_BY_ID = {item.id: item for item in BOOK}
_ALIAS: dict[str, Underlying] = {}
for _item in BOOK:
    _ALIAS[_item.id.upper()] = _item
    for _alias in _item.aliases:
        _ALIAS[_alias.upper()] = _item


def _clean(raw: str) -> str:
    text = (raw or "").strip().upper()
    text = text.replace("<OMON>", "").replace("<DES>", "").replace("<GP>", "")
    text = " ".join(text.split())
    if text.endswith(" EQUITY"):
        text = text[: -len(" EQUITY")].strip()
    if text.endswith(" INDEX"):
        text = text[: -len(" INDEX")].strip()
    return text


def resolve(raw: str | None) -> Underlying | None:
    """Map a typed code onto one of the eight underlyings. Unknown names return None."""
    if raw is None:
        return None
    key = _clean(raw)
    if not key:
        return None
    hit = _ALIAS.get(key)
    if hit:
        return hit
    compact = key.replace(" ", "").replace("-", "")
    hit = _ALIAS.get(compact)
    if hit:
        return hit
    if compact.endswith(".HK"):
        stem = compact[:-3].lstrip("0") or "0"
        return _ALIAS.get(stem) or _ALIAS.get(compact)
    if compact.isdigit():
        stem = compact.lstrip("0") or "0"
        return _ALIAS.get(stem)
    return None


def get(underlying_id: str) -> Underlying | None:
    return _BY_ID.get(underlying_id) or resolve(underlying_id)


def book_ids() -> list[str]:
    return [item.id for item in BOOK]


def expected_contracts() -> list[dict[str, str | int]]:
    return [
        {
            "id": item.id,
            "conid": item.conid,
            "exchange": item.ib_exchange,
            "symbol": item.ib_symbol,
        }
        for item in BOOK
    ]
