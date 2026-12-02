"""UC-19: save the mail texts (greeting, intro, closing, signature)."""

from backend.core.base import BaseService
from backend.features.daily_production_report.business.access_business import AccessBusiness
from backend.features.daily_production_report.business.settings_business import SettingsBusiness
from backend.features.daily_production_report.dto.common_dto import ActionResponse
from backend.features.daily_production_report.dto.settings_dto import MailSettingsDTO
from backend.features.daily_production_report.models.mail_settings import MailSettings
from backend.features.daily_production_report.repositories.mail_settings_repository import MailSettingsRepository


class SaveMailSettingsService(BaseService[MailSettingsDTO, ActionResponse]):
    def __init__(self) -> None:
        self.mail = MailSettingsRepository()

    def execute(self, request: MailSettingsDTO) -> ActionResponse:
        access_business = AccessBusiness()
        access = access_business.access_from(self.current_user)
        access_business.ensure_approver(access)
        values = {**request.model_dump(), "updated_by": access.username}
        stored = self.mail.current()
        settings = stored.model_copy(update=values) if stored else MailSettings.model_construct(**values)
        SettingsBusiness().ensure_mail(settings)  # BR-66
        self.mail.save(MailSettings.model_validate(settings.model_dump()))
        self.logger.info("Mail settings saved by %s", access.username or "system")
        return ActionResponse(message="Đã lưu nội dung mail.")
