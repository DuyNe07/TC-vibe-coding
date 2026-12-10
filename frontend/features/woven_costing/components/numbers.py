"""Number text shared by the costsheet screens."""

from datetime import datetime
from decimal import Decimal

from frontend.features.woven_costing.components.i18n import format_number


def number_text(value: Decimal | float | None, digits: int = 2) -> str:
    """Fix 2026-12-03/04: a tiny negative gap that rounds to zero (-0,001) is written "0,00", never "-0,00"."""
    text = format_number(value, digits)
    return text[1:] if text.startswith("-") and not any(c in "123456789" for c in text) else text


def local_dt(value):  # type: ignore[no-untyped-def]
    """Fix 2026-12-07: times are stored in world time (UTC); tables showed them 7 hours early. Return the local time
    (Viet Nam) without zone so the table column shows the clock the user sees."""
    if isinstance(value, datetime) and value.tzinfo is not None:
        return value.astimezone().replace(tzinfo=None)
    return value
