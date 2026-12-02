"""UC-22 / UC-23: uploaded history file of the selected kind -> history records (5.2 - 5.5)."""

from backend.core.base import BaseBuilder, UploadedFileDTO
from backend.features.daily_production_report.builders.history_template_reader_builder import (
    HistoryTemplateReaderBuilder,
)
from backend.features.daily_production_report.builders.legacy_dyeing_builder import LegacyDyeingBuilder
from backend.features.daily_production_report.builders.legacy_knitting_builder import LegacyKnittingBuilder
from backend.features.daily_production_report.builders.legacy_spinning_builder import LegacySpinningBuilder
from backend.features.daily_production_report.models.enums import HistoryFileKind
from backend.features.daily_production_report.models.history_record import HistoryRecord


class HistoryRecordsBuilder(BaseBuilder[list[HistoryRecord]]):
    def __init__(self, kind: HistoryFileKind, file: UploadedFileDTO, year: int) -> None:
        self.kind = kind
        self.file = file
        self.year = year

    def build(self) -> list[HistoryRecord]:
        if self.kind == HistoryFileKind.KNITTING:
            return LegacyKnittingBuilder(self.file, self.year).build()
        if self.kind == HistoryFileKind.DYEING:
            return LegacyDyeingBuilder(self.file).build()
        if self.kind == HistoryFileKind.SPINNING:
            return LegacySpinningBuilder(self.file).build()
        return HistoryTemplateReaderBuilder(self.file).build()
