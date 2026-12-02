"""UC-26: settings of Screen 5 (stored values, or the initial values of section 4)."""

from collections.abc import Callable
from datetime import datetime

from backend.core.base import BaseService, EmptyRequest
from backend.features.daily_production_report.builders.settings_response_builder import SettingsResponseBuilder
from backend.features.daily_production_report.business.calendar_business import vietnam_now
from backend.features.daily_production_report.business.settings_business import SettingsBusiness
from backend.features.daily_production_report.business.threshold_business import ThresholdBusiness
from backend.features.daily_production_report.dto.settings_dto import SettingsResponse
from backend.features.daily_production_report.repositories.fixed_target_repository import FixedTargetRepository
from backend.features.daily_production_report.repositories.holiday_repository import HolidayRepository
from backend.features.daily_production_report.repositories.mail_settings_repository import MailSettingsRepository
from backend.features.daily_production_report.repositories.note_template_repository import NoteTemplateRepository
from backend.features.daily_production_report.repositories.note_threshold_repository import NoteThresholdRepository


class GetSettingsService(BaseService[EmptyRequest, SettingsResponse]):
    def __init__(self, clock: Callable[[], datetime] | None = None) -> None:
        self.clock = clock or vietnam_now
        self.targets = FixedTargetRepository()
        self.thresholds = NoteThresholdRepository()
        self.templates = NoteTemplateRepository()
        self.holidays = HolidayRepository()
        self.mail = MailSettingsRepository()

    def execute(self, request: EmptyRequest) -> SettingsResponse:
        settings = SettingsBusiness()
        templates = settings.templates_or_default(self.templates.list_all(), self.templates.never_saved())
        response = SettingsResponseBuilder(
            today=self.clock().date(),
            targets=self.targets.list_all(),
            thresholds=ThresholdBusiness().settings(self.thresholds.list_all()),
            templates=templates,
            holidays=self.holidays.list_all(),
            mail=settings.mail_or_default(self.mail.current()),
        ).build()
        self.logger.info(
            "Settings: %s targets, %s templates, %s holidays",
            len(response.targets),
            len(templates),
            len(response.holidays),
        )
        return response
