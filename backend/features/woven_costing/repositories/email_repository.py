"""Persistence of the e-mail extension (2026-12-03): addresses 4.36, switched-off types 4.37, e-mail log 4.38.
Deleting = the delete flag of the framework."""

from backend.core.base import SqlRepository
from backend.features.woven_costing.models.email import EmailLog, EmailPreference, RecipientEmail


class RecipientEmailRepository(SqlRepository[RecipientEmail]):
    def of(self, username: str) -> RecipientEmail | None:
        needle = username.strip().lower()
        return self.find_one(lambda r: r.username.lower() == needle)


class EmailPreferenceRepository(SqlRepository[EmailPreference]):
    def of_user(self, username: str) -> list[EmailPreference]:
        needle = username.strip().lower()
        return self.find(lambda p: p.username.lower() == needle)


class EmailLogRepository(SqlRepository[EmailLog]):
    def newest_first(self) -> list[EmailLog]:
        return sorted(self.list_all(), key=lambda e: e.sent_at, reverse=True)
