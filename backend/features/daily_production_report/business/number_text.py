"""Vietnamese number text used inside user messages (dot thousands, comma decimals: 67,7)."""

from decimal import ROUND_HALF_UP, Decimal


def round_half_up(value: Decimal, decimals: int) -> Decimal:
    """Round 0.5 up (section 7, BR-58)."""
    return value.quantize(Decimal(1).scaleb(-decimals), rounding=ROUND_HALF_UP)


def vn_number(value: Decimal, decimals: int = 0) -> str:
    """``Decimal("37500")`` -> ``"37.500"``; ``Decimal("67.69"), 1`` -> ``"67,7"``."""
    text = f"{round_half_up(value, decimals):,.{decimals}f}"
    return text.replace(",", "_").replace(".", ",").replace("_", ".")


def vn_plain(value: Decimal) -> str:
    """A number without forced decimals: 8.5 -> "8,5", 70 -> "70"."""
    normalized = value.normalize()
    decimals = max(0, -normalized.as_tuple().exponent)  # type: ignore[operator]
    return vn_number(value, decimals)
