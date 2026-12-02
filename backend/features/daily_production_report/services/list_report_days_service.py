"""UC-27: latest report days the user may open on Screen 4 (BR-05, BR-53)."""

from backend.core.base import BaseService
from backend.features.daily_production_report.business.access_business import AccessBusiness
from backend.features.daily_production_report.business.calendar_business import CalendarBusiness
from backend.features.daily_production_report.business.report_business import ReportBusiness
from backend.features.daily_production_report.dto.report_dto import (
    ListReportDaysRequest,
    ReportDayRowDTO,
    ReportDaysResponse,
)
from backend.features.daily_production_report.repositories.daily_report_repository import DailyReportRepository
from backend.features.daily_production_report.repositories.holiday_repository import HolidayRepository


class ListReportDaysService(BaseService[ListReportDaysRequest, ReportDaysResponse]):
    def __init__(self) -> None:
        self.reports = DailyReportRepository()
        self.holidays = HolidayRepository()

    def execute(self, request: ListReportDaysRequest) -> ReportDaysResponse:
        access = AccessBusiness().access_from(self.current_user)
        calendar = CalendarBusiness(self.holidays.dates())
        business = ReportBusiness()
        reports = self.reports.list_all()
        visible = business.visible_days(reports, calendar.is_working_day, access.is_approver, request.limit)
        self.logger.info("Report days: %s visible (approver=%s)", len(visible), access.is_approver)
        return ReportDaysResponse(
            rows=[
                ReportDayRowDTO(report_date=r.report_date, status=r.status.value, approved_by=r.approved_by)
                for r in visible
            ],
            latest_viewable=business.latest_viewable(reports, calendar.is_working_day),
        )
