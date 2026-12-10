"""Persistence of 4.40 (language of each user). Deleting = the delete flag of the framework."""

from backend.core.base import SqlRepository
from backend.features.woven_costing.models.user_language import AppLanguage, UserLanguage


class UserLanguageRepository(SqlRepository[UserLanguage]):
    def of(self, username: str) -> UserLanguage | None:
        needle = username.strip().lower()
        return self.find_one(lambda r: r.username.lower() == needle)

    def language_of(self, username: str | None) -> AppLanguage:
        """BR-177: the language of the user; nobody logged in (system, tests) or no row -> Tiếng Việt."""
        found = self.of(username) if username else None
        return found.language if found else AppLanguage.VI
