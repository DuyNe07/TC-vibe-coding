"""Note templates (table <developer>__daily_production_report__note_template)."""

from backend.core.base import SqlRepository
from backend.features.daily_production_report.models.note_template import NoteTemplate


class NoteTemplateRepository(SqlRepository[NoteTemplate]):
    def never_saved(self) -> bool:
        """True while the approver never saved the list (the initial sentences of 4.8 are used)."""
        return not self.list_all() and not self.list_deleted()
