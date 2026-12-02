"""UC-21: download the history template (5.2)."""

from backend.core.base import BaseService, EmptyRequest, FileDownloadDTO
from backend.features.daily_production_report.builders.history_template_builder import HistoryTemplateBuilder


class DownloadHistoryTemplateService(BaseService[EmptyRequest, FileDownloadDTO]):
    def execute(self, request: EmptyRequest) -> FileDownloadDTO:
        self.logger.info("History template downloaded")
        return HistoryTemplateBuilder().build()
