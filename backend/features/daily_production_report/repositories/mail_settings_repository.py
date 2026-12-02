"""The one mail settings record (table <developer>__daily_production_report__mail_settings)."""

from backend.core.base import SqlRepository
from backend.features.daily_production_report.models.mail_settings import MailSettings


class MailSettingsRepository(SqlRepository[MailSettings]):
    def current(self) -> MailSettings | None:
        rows = sorted(self.list_all(), key=lambda row: row.updated_at)
        return rows[-1] if rows else None
