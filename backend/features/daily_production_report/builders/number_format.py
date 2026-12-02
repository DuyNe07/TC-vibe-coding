"""BR-58 number formatting of the report and the mail (English style: 25,075 / 77.2% / $42.13; 0.5 rounds up)."""

from decimal import ROUND_HALF_UP, Decimal

EMPTY = "-"


def _rounded(value: Decimal, decimals: int) -> Decimal:
    return value.quantize(Decimal(1).scaleb(-decimals), rounding=ROUND_HALF_UP)


def number(value: Decimal | None, decimals: int = 0) -> str:
    """kg, metres, yds, pcs, machines, people: integers (weaving / spinning rounded when shown)."""
    return EMPTY if value is None else f"{_rounded(value, decimals):,.{decimals}f}"


def money(value: Decimal | None) -> str:
    return EMPTY if value is None else f"${_rounded(value, 2):,.2f}"


def hours(value: Decimal | None) -> str:
    return number(value, 2)


def pct(value: Decimal | None, decimals: int = 1) -> str:
    return EMPTY if value is None else f"{_rounded(value, decimals):,.{decimals}f}%"


def pct0(value: Decimal | None) -> str:
    return pct(value, 0)


def pct2(value: Decimal | None) -> str:
    return pct(value, 2)


def plain(value: Decimal | None) -> str:
    """A setting value without useless zeros: 1 -> "1", 1.5 -> "1.5"."""
    if value is None:
        return EMPTY
    text = f"{value.normalize():f}"
    return text
