"""Number text shared by the costsheet screens."""

from decimal import Decimal

from frontend.core.formatting import format_number


def number_text(value: Decimal | float | None, digits: int = 2) -> str:
    """Fix 2026-12-03/04: a tiny negative gap that rounds to zero (-0,001) is written "0,00", never "-0,00"."""
    text = format_number(value, digits)
    return text[1:] if text.startswith("-") and not any(c in "123456789" for c in text) else text
