"""UC-08: the 6-section report of a day (Screen 3 for the approver, Screen 4 for viewers)."""

from collections.abc import Callable
from datetime import datetime

from backend.core.base import BaseService
from backend.features.daily_production_report.builders.report_sections_builder import ReportSectionsBuilder
from backend.features.daily_production_report.business.access_business import AccessBusiness
from backend.features.daily_production_report.business.calendar_business import CalendarBusiness, vietnam_now
from backend.features.daily_production_report.business.report_assembly_business import ReportAssemblyBusiness
from backend.features.daily_production_report.business.report_business import ReportBusiness
from backend.features.daily_production_report.business.settings_business import SettingsBusiness
from backend.features.daily_production_report.dto.common_dto import ReportDateRequest
from backend.features.daily_production_report.dto.report_dto import DailyReportResponse
from backend.features.daily_production_report.models.enums import ReportStatus
from backend.features.daily_production_report.repositories.daily_report_repository import DailyReportRepository
from backend.features.daily_production_report.repositories.dyeing_plan_repository import DyeingPlanRepository
from backend.features.daily_production_report.repositories.fixed_target_repository import FixedTargetRepository
from backend.features.daily_production_report.repositories.holiday_repository import HolidayRepository
from backend.features.daily_production_report.repositories.mail_settings_repository import MailSettingsRepository
from backend.features.daily_production_report.repositories.unit_daily_entry_repository import (
    UnitDailyEntryRepository,
)

NO_APPROVED_REPORT = "Chưa có báo cáo nào được duyệt."


class GetDailyReportService(BaseService[ReportDateRequest, DailyReportResponse]):
    def __init__(self, clock: Callable[[], datetime] | None = None) -> None:
        self.clock = clock or vietnam_now
        self.entries = UnitDailyEntryRepository()
        self.reports = DailyReportRepository()
        self.targets = FixedTargetRepository()
        self.plans = DyeingPlanRepository()
        self.holidays = HolidayRepository()
        self.mail = MailSettingsRepository()
        self.report_business = ReportBusiness()

    def execute(self, request: ReportDateRequest) -> DailyReportResponse:
        access = AccessBusiness().access_from(self.current_user)
        calendar = CalendarBusiness(self.holidays.dates())
        day = request.report_date
        if day is None:
            if access.is_approver:
                day = calendar.default_date(self.clock().date())
            else:
                day = self.report_business.latest_viewable(self.reports.list_all(), calendar.is_working_day)
        if day is None:
            return DailyReportResponse(message=NO_APPROVED_REPORT)
        if calendar.is_rest_day(day):
            return DailyReportResponse(
                report_date=day, is_rest_day=True, message=self.report_business.rest_day_message(day)
            )
        report = self.reports.by_date(day)
        status = self.report_business.status_of(report)
        if not self.report_business.is_viewable(report, access.is_approver):
            self.logger.info("Report %s not viewable by %s (%s)", day, access.username, status.value)
            return DailyReportResponse(
                report_date=day, status=status.value, message=self.report_business.not_approved_message(day)
            )
        entries = self.entries.by_date(day)
        assembly = ReportAssemblyBusiness()
        plan = self.plans.by_month(f"{day:%Y-%m}")
        units = assembly.units(day, report, entries, self.targets.list_all(), plan)
        mail = SettingsBusiness.mail_or_default(self.mail.current())
        texts = assembly.texts(day, report, entries, mail.intro_template)
        sections = ReportSectionsBuilder(units, texts).build()
        missing = self.report_business.missing_units(entries) if status == ReportStatus.RECEIVING else []
        self.logger.info("Report %s (%s): %s units missing", day, status.value, len(missing))
        return DailyReportResponse(
            report_date=day,
            status=status.value,
            subject=texts.subject,
            sections=sections,
            missing_units=missing,
            approved_by=report.approved_by if report else "",
            approved_at=report.approved_at if report else None,
            reopen_reason=report.reopen_reason if report else "",
            reopened_by=report.reopened_by if report else "",
            reopened_at=report.reopened_at if report else None,
            viewable=True,
        )
