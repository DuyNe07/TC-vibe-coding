"""UC-13: mail subject and body of a day, to copy into Outlook (only once approved, BR-54)."""

from collections.abc import Callable
from datetime import datetime

from backend.core.base import BaseService
from backend.features.daily_production_report.builders.mail_body_builder import MailBodyBuilder
from backend.features.daily_production_report.builders.report_sections_builder import ReportSectionsBuilder
from backend.features.daily_production_report.business.access_business import AccessBusiness
from backend.features.daily_production_report.business.calendar_business import CalendarBusiness, vietnam_now
from backend.features.daily_production_report.business.report_assembly_business import ReportAssemblyBusiness
from backend.features.daily_production_report.business.report_business import ReportBusiness
from backend.features.daily_production_report.business.settings_business import SettingsBusiness
from backend.features.daily_production_report.dto.common_dto import ReportDateRequest
from backend.features.daily_production_report.dto.report_dto import MailContentResponse
from backend.features.daily_production_report.repositories.daily_report_repository import DailyReportRepository
from backend.features.daily_production_report.repositories.dyeing_plan_repository import DyeingPlanRepository
from backend.features.daily_production_report.repositories.fixed_target_repository import FixedTargetRepository
from backend.features.daily_production_report.repositories.holiday_repository import HolidayRepository
from backend.features.daily_production_report.repositories.mail_settings_repository import MailSettingsRepository
from backend.features.daily_production_report.repositories.unit_daily_entry_repository import (
    UnitDailyEntryRepository,
)

APPROVE_FIRST = "Duyệt báo cáo trước khi chép nội dung mail."


class GetMailContentService(BaseService[ReportDateRequest, MailContentResponse]):
    def __init__(self, clock: Callable[[], datetime] | None = None) -> None:
        self.clock = clock or vietnam_now
        self.entries = UnitDailyEntryRepository()
        self.reports = DailyReportRepository()
        self.targets = FixedTargetRepository()
        self.plans = DyeingPlanRepository()
        self.holidays = HolidayRepository()
        self.mail = MailSettingsRepository()

    def execute(self, request: ReportDateRequest) -> MailContentResponse:
        access = AccessBusiness().access_from(self.current_user)
        report_business = ReportBusiness()
        calendar = CalendarBusiness(self.holidays.dates())
        day = request.report_date or calendar.default_date(self.clock().date())
        if calendar.is_rest_day(day):
            return MailContentResponse(message=report_business.rest_day_message(day))
        report = self.reports.by_date(day)
        if not report_business.is_viewable(report, access.is_approver):
            return MailContentResponse(message=report_business.not_approved_message(day))
        entries = self.entries.by_date(day)
        assembly = ReportAssemblyBusiness()
        units = assembly.units(day, report, entries, self.targets.list_all(), self.plans.by_month(f"{day:%Y-%m}"))
        mail = SettingsBusiness.mail_or_default(self.mail.current())
        texts = assembly.texts(day, report, entries, mail.intro_template)
        body = MailBodyBuilder(mail, texts.intro, ReportSectionsBuilder(units, texts).build()).build()
        can_copy = report_business.can_copy_mail(report)
        self.logger.info("Mail content %s: can_copy=%s", day, can_copy)
        return MailContentResponse(
            subject=texts.subject, body=body, can_copy=can_copy, message="" if can_copy else APPROVE_FIRST
        )
