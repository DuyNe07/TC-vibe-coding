"""UC-07: which units sent their numbers for a report date (Screen 2)."""

from collections import Counter
from collections.abc import Callable
from datetime import datetime

from backend.core.base import BaseService
from backend.features.daily_production_report.business.calculation_business import CalculationBusiness
from backend.features.daily_production_report.business.calendar_business import CalendarBusiness, vietnam_now
from backend.features.daily_production_report.business.entry_business import EntryBusiness
from backend.features.daily_production_report.business.report_business import ReportBusiness
from backend.features.daily_production_report.business.threshold_business import ThresholdBusiness
from backend.features.daily_production_report.constants import UNITS
from backend.features.daily_production_report.dto.common_dto import ReportDateRequest
from backend.features.daily_production_report.dto.status_dto import SubmissionRowDTO, SubmissionStatusResponse
from backend.features.daily_production_report.models.enums import DisplayStatus, EntryStatus
from backend.features.daily_production_report.models.unit_daily_entry import UnitDailyEntry
from backend.features.daily_production_report.repositories.daily_report_repository import DailyReportRepository
from backend.features.daily_production_report.repositories.dyeing_plan_repository import DyeingPlanRepository
from backend.features.daily_production_report.repositories.fixed_target_repository import FixedTargetRepository
from backend.features.daily_production_report.repositories.holiday_repository import HolidayRepository
from backend.features.daily_production_report.repositories.note_threshold_repository import NoteThresholdRepository
from backend.features.daily_production_report.repositories.unit_daily_entry_repository import (
    UnitDailyEntryRepository,
)

REST_DAY_MESSAGE = "Ngày nghỉ - không có báo cáo"


class GetSubmissionStatusService(BaseService[ReportDateRequest, SubmissionStatusResponse]):
    def __init__(self, clock: Callable[[], datetime] | None = None) -> None:
        self.clock = clock or vietnam_now
        self.entries = UnitDailyEntryRepository()
        self.reports = DailyReportRepository()
        self.targets = FixedTargetRepository()
        self.plans = DyeingPlanRepository()
        self.holidays = HolidayRepository()
        self.thresholds = NoteThresholdRepository()

    def execute(self, request: ReportDateRequest) -> SubmissionStatusResponse:
        now = self.clock()
        calendar = CalendarBusiness(self.holidays.dates())
        day = request.report_date or calendar.default_date(now.date())
        working = calendar.is_working_day(day)
        deadline = calendar.deadline(day)
        entries = self.entries.by_date(day)
        entry_business = EntryBusiness()
        rows = []
        for unit in UNITS:
            entry = entries.get(unit.code)
            if not working and entry is None:
                continue  # rest day: only the units that sent numbers
            rows.append(
                SubmissionRowDTO(
                    unit_code=unit.code.value,
                    unit_name=unit.name,
                    status_label=entry_business.display_status(entry, deadline, now).value,
                    first_submitted_at=entry.first_submitted_at if entry else None,
                    last_edited_at=entry.last_edited_at if entry else None,
                    last_edited_by=entry.last_edited_by if entry else "",
                    has_breach=self._has_breach(entry),
                    return_reason=entry.return_reason if entry and entry.status == EntryStatus.RETURNED else "",
                )
            )
        counts = Counter(row.status_label for row in rows)
        self.logger.info("Submission status %s: %s", day, dict(counts))
        return SubmissionStatusResponse(
            report_date=day,
            is_rest_day=not working,
            deadline=deadline,
            report_status=ReportBusiness().status_of(self.reports.by_date(day)).value if working else "",
            counts={status.value: counts.get(status.value, 0) for status in DisplayStatus},
            rows=rows,
            message="" if working else REST_DAY_MESSAGE,
        )

    def _has_breach(self, entry: UnitDailyEntry | None) -> bool:
        if entry is None or not entry.has_numbers:
            return False
        calculation, threshold = CalculationBusiness(), ThresholdBusiness()
        plan = self.plans.by_month(f"{entry.report_date:%Y-%m}")
        targets = calculation.targets(entry.unit_code, entry.report_date, self.targets.list_all(), plan)
        metrics = calculation.calculate(entry.unit_code, entry.values, targets)
        return bool(threshold.breaches(entry.unit_code, metrics, threshold.settings(self.thresholds.list_all())))
