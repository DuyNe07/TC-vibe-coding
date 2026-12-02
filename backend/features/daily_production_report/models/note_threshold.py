"""Stored value of one note threshold (4.6). Missing rows use the defaults of constants.THRESHOLDS."""

from decimal import Decimal

from backend.core.base import BaseEntity


class NoteThreshold(BaseEntity):
    key: str
    value: Decimal
    active: bool = True
    updated_by: str = ""
