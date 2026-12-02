"""UC-18: save the holidays table of Screen 5 (full list: missing rows are flagged deleted, BR-65)."""

from backend.core.base import BaseService
from backend.features.daily_production_report.business.access_business import AccessBusiness
from backend.features.daily_production_report.business.settings_business import SettingsBusiness
from backend.features.daily_production_report.dto.common_dto import ActionResponse
from backend.features.daily_production_report.dto.settings_dto import SaveHolidaysRequest
from backend.features.daily_production_report.models.enums import ReportStatus
from backend.features.daily_production_report.models.holiday import Holiday
from backend.features.daily_production_report.repositories.daily_report_repository import DailyReportRepository
from backend.features.daily_production_report.repositories.holiday_repository import HolidayRepository

DEFAULT_NAME = "Holiday"


class SaveHolidaysService(BaseService[SaveHolidaysRequest, ActionResponse]):
    def __init__(self) -> None:
        self.holidays = HolidayRepository()
        self.reports = DailyReportRepository()

    def execute(self, request: SaveHolidaysRequest) -> ActionResponse:
        access_business = AccessBusiness()
        access_business.ensure_approver(access_business.access_from(self.current_user))
        stored = {holiday.holiday_date: holiday for holiday in self.holidays.list_all()}
        wanted = {row.holiday_date: (row.name.strip() or DEFAULT_NAME)[:100] for row in request.rows}
        added = sorted(set(wanted) - set(stored))
        removed = sorted(set(stored) - set(wanted))
        approved = {r.report_date for r in self.reports.list_all() if r.status == ReportStatus.APPROVED}
        SettingsBusiness().ensure_holidays([row.holiday_date for row in request.rows], [*added, *removed], approved)
        changes = [Holiday(holiday_date=day, name=wanted[day]) for day in added]
        changes += [
            stored[day].model_copy(update={"name": name})
            for day, name in wanted.items()
            if day in stored and stored[day].name != name
        ]
        if changes:
            self.holidays.save_many(changes)
        for day in removed:
            self.holidays.delete(stored[day].id)
        self.logger.info(
            "Holidays: %s added, %s removed, %s renamed", len(added), len(removed), len(changes) - len(added)
        )
        messages = [f"Đã thêm ngày lễ {day:%d/%m/%Y}." for day in added]
        messages += [f"Đã xoá ngày lễ {day:%d/%m/%Y}." for day in removed]
        return ActionResponse(message=" ".join(messages) or "Đã lưu ngày lễ.")
