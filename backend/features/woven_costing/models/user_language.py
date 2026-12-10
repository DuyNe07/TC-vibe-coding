"""4.40 the language each user chose on the app (UC-102, extension 2026-12-09). No row = Tiếng Việt."""

from datetime import datetime
from enum import StrEnum

from backend.core.base import BaseEntity


class AppLanguage(StrEnum):
    VI = "Tiếng Việt"
    EN = "English"


class UserLanguage(BaseEntity):
    """One user who chose a language (username compared without case)."""

    username: str
    language: AppLanguage = AppLanguage.VI
    updated_at: datetime
