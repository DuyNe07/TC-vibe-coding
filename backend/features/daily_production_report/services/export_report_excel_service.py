"""UC-14: Excel file of the report of a day (5.6)."""

from collections.abc import Callable
from datetime import datetime

from backend.core.base import BaseService, FileDownloadDTO
from backend.features.daily_production_report.builders.report_excel_builder import ReportExcelBuilder
from backend.features.daily_production_report.builders.report_sections_builder import ReportSectionsBuilder
from backend.features.daily_production_report.business.access_business import AccessBusiness
from backend.features.daily_production_report.business.calendar_business import CalendarBusiness, vietnam_now
from backend.features.daily_production_report.business.report_assembly_business import ReportAssemblyBusiness
from backend.features.daily_production_report.business.report_business import ReportBusiness
from backend.features.daily_production_report.business.settings_business import SettingsBusiness
from backend.features.daily_production_report.dto.common_dto import ReportDateRequest
from backend.features.daily_production_report.exceptions import ReportNotAvailableError
from backend.features.daily_production_report.repositories.daily_report_repository import DailyReportRepository
from backend.features.daily_production_report.repositories.dyeing_plan_repository import DyeingPlanRepository
from backend.features.daily_production_report.repositories.fixed_target_repository import FixedTargetRepository
from backend.features.daily_production_report.repositories.holiday_repository import HolidayRepository
from backend.features.daily_production_report.repositories.mail_settings_repository import MailSettingsRepository
from backend.features.daily_production_report.repositories.unit_daily_entry_repository import (
    UnitDailyEntryRepository,
)


class ExportReportExcelService(BaseService[ReportDateRequest, FileDownloadDTO]):
    def __init__(self, clock: Callable[[], datetime] | None = None) -> None:
        self.clock = clock or vietnam_now
        self.entries = UnitDailyEntryRepository()
        self.reports = DailyReportRepository()
        self.targets = FixedTargetRepository()
        self.plans = DyeingPlanRepository()
        self.holidays = HolidayRepository()
        self.mail = MailSettingsRepository()

    def execute(self, request: ReportDateRequest) -> FileDownloadDTO:
        access = AccessBusiness().access_from(self.current_user)
        report_business = ReportBusiness()
        calendar = CalendarBusiness(self.holidays.dates())
        day = request.report_date or calendar.default_date(self.clock().date())
        if calendar.is_rest_day(day):
            raise ReportNotAvailableError(report_business.rest_day_message(day))
        report = self.reports.by_date(day)
        if not report_business.is_viewable(report, access.is_approver):
            raise ReportNotAvailableError(report_business.not_approved_message(day))  # BR-53
        entries = self.entries.by_date(day)
        assembly = ReportAssemblyBusiness()
        units = assembly.units(day, report, entries, self.targets.list_all(), self.plans.by_month(f"{day:%Y-%m}"))
        texts = assembly.texts(
            day, report, entries, SettingsBusiness.mail_or_default(self.mail.current()).intro_template
        )
        sections = ReportSectionsBuilder(units, texts).build()
        self.logger.info("Excel report %s exported", day)
        return ReportExcelBuilder(day, texts.subject, sections).build()
