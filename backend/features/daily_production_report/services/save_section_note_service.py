"""UC-10: the approver edits the note of a report section, or takes the units' notes back."""

from collections.abc import Callable
from datetime import datetime

from backend.core.base import BaseService
from backend.features.daily_production_report.business.access_business import AccessBusiness
from backend.features.daily_production_report.business.calendar_business import CalendarBusiness, vietnam_now
from backend.features.daily_production_report.business.entry_business import EntryBusiness
from backend.features.daily_production_report.business.report_business import ReportBusiness
from backend.features.daily_production_report.constants import SECTION_NAMES
from backend.features.daily_production_report.dto.common_dto import ActionResponse
from backend.features.daily_production_report.dto.report_dto import SaveSectionNoteRequest
from backend.features.daily_production_report.models.action_log import ActionLog
from backend.features.daily_production_report.models.enums import ActionType
from backend.features.daily_production_report.repositories.action_log_repository import ActionLogRepository
from backend.features.daily_production_report.repositories.daily_report_repository import DailyReportRepository
from backend.features.daily_production_report.repositories.holiday_repository import HolidayRepository


class SaveSectionNoteService(BaseService[SaveSectionNoteRequest, ActionResponse]):
    def __init__(self, clock: Callable[[], datetime] | None = None) -> None:
        self.clock = clock or vietnam_now
        self.reports = DailyReportRepository()
        self.holidays = HolidayRepository()
        self.logs = ActionLogRepository()

    def execute(self, request: SaveSectionNoteRequest) -> ActionResponse:
        access_business, report_business = AccessBusiness(), ReportBusiness()
        access = access_business.access_from(self.current_user)
        access_business.ensure_approver(access)
        day, number = request.report_date, request.section_number
        calendar = CalendarBusiness(self.holidays.dates())
        report_business.ensure_working_day(day, calendar.is_working_day(day))
        report = self.reports.by_date(day)
        EntryBusiness().ensure_not_locked(report, True, day)  # BR-52
        text = report_business.edited_note(request.text)  # BR-12
        base = report if report is not None else report_business.new_report(day)
        notes = dict(base.section_notes)
        if text is None:
            notes.pop(str(number), None)
        else:
            notes[str(number)] = text
        self.reports.save(base.model_copy(update={"section_notes": notes}))
        name = SECTION_NAMES[number]
        detail = f"Phần {name}: " + ("lấy lại ghi chú của ngành" if text is None else "sửa ghi chú")
        self.logs.add(
            ActionLog(
                at=self.clock(), username=access.username, action=ActionType.EDIT_NOTE, report_date=day, detail=detail
            )
        )
        self.logger.info("Section %s note of %s %s", number, day, "reset" if text is None else "edited")
        if text is None:
            return ActionResponse(message=f"Đã lấy lại ghi chú của ngành cho phần {name}.")
        return ActionResponse(message=f"Đã lưu ghi chú phần {name}.")
