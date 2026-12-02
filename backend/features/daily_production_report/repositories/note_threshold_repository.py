"""Stored threshold values (table <developer>__daily_production_report__note_threshold)."""

from backend.core.base import SqlRepository
from backend.features.daily_production_report.models.note_threshold import NoteThreshold


class NoteThresholdRepository(SqlRepository[NoteThreshold]):
    def by_key(self, key: str) -> NoteThreshold | None:
        found = self.find_by(key=key)
        return found[0] if found else None
