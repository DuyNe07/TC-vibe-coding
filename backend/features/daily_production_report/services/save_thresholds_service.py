"""UC-16: save the note thresholds table of Screen 5 (values and on / off)."""

from backend.core.base import BaseService
from backend.features.daily_production_report.business.access_business import AccessBusiness
from backend.features.daily_production_report.business.settings_business import SettingsBusiness
from backend.features.daily_production_report.dto.common_dto import ActionResponse
from backend.features.daily_production_report.dto.settings_dto import SaveThresholdsRequest
from backend.features.daily_production_report.models.note_threshold import NoteThreshold
from backend.features.daily_production_report.repositories.note_threshold_repository import NoteThresholdRepository


class SaveThresholdsService(BaseService[SaveThresholdsRequest, ActionResponse]):
    def __init__(self) -> None:
        self.thresholds = NoteThresholdRepository()

    def execute(self, request: SaveThresholdsRequest) -> ActionResponse:
        access_business = AccessBusiness()
        access = access_business.access_from(self.current_user)
        access_business.ensure_approver(access)
        settings = SettingsBusiness()
        to_save = []
        for row in request.rows:
            key = row.key or row.rule_code
            settings.ensure_threshold(key, row.value)  # BR-63
            values = {"value": row.value, "active": row.active, "updated_by": access.username}
            stored = self.thresholds.by_key(key)
            to_save.append(stored.model_copy(update=values) if stored else NoteThreshold(key=key, **values))
        self.thresholds.save_many(to_save)
        self.logger.info("Saved %s thresholds", len(to_save))
        return ActionResponse(message="Đã lưu ngưỡng ghi chú.")
