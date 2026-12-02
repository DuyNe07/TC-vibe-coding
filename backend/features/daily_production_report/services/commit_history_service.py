"""UC-23: save the valid rows of a history file (BR-74, BR-75)."""

from collections import Counter
from collections.abc import Callable
from datetime import date, datetime
from decimal import Decimal

from backend.core.base import BaseService
from backend.features.daily_production_report.builders.history_records_builder import HistoryRecordsBuilder
from backend.features.daily_production_report.business.access_business import AccessBusiness
from backend.features.daily_production_report.business.calculation_business import CalculationBusiness
from backend.features.daily_production_report.business.calendar_business import CalendarBusiness, vietnam_now
from backend.features.daily_production_report.business.file_rules import ExcelFileRule
from backend.features.daily_production_report.business.history_business import HistoryBusiness
from backend.features.daily_production_report.dto.history_dto import HistoryCommitResponse, HistoryFileRequest
from backend.features.daily_production_report.models.action_log import ActionLog
from backend.features.daily_production_report.models.enums import ActionType, HistoryResult, UnitCode
from backend.features.daily_production_report.repositories.action_log_repository import ActionLogRepository
from backend.features.daily_production_report.repositories.daily_report_repository import DailyReportRepository
from backend.features.daily_production_report.repositories.dyeing_plan_repository import DyeingPlanRepository
from backend.features.daily_production_report.repositories.fixed_target_repository import FixedTargetRepository
from backend.features.daily_production_report.repositories.holiday_repository import HolidayRepository
from backend.features.daily_production_report.repositories.unit_daily_entry_repository import (
    UnitDailyEntryRepository,
)


class CommitHistoryService(BaseService[HistoryFileRequest, HistoryCommitResponse]):
    def __init__(self, clock: Callable[[], datetime] | None = None) -> None:
        self.clock = clock or vietnam_now
        self.entries = UnitDailyEntryRepository()
        self.reports = DailyReportRepository()
        self.targets = FixedTargetRepository()
        self.plans = DyeingPlanRepository()
        self.holidays = HolidayRepository()
        self.logs = ActionLogRepository()

    def execute(self, request: HistoryFileRequest) -> HistoryCommitResponse:
        access_business = AccessBusiness()
        access = access_business.access_from(self.current_user)
        access_business.ensure_approver(access)
        ExcelFileRule().check(request.file)  # BR-70
        now = self.clock()
        records = HistoryRecordsBuilder(request.file_kind, request.file, request.year).build()
        stored_targets = self.targets.list_all()
        plans = {plan.month: plan for plan in self.plans.list_all()}
        calculation = CalculationBusiness()

        def targets_of(unit: UnitCode, day: date) -> dict[str, Decimal | None]:
            return calculation.targets(unit, day, stored_targets, plans.get(f"{day:%Y-%m}"))

        existing, reports = self.entries.by_key(), self.reports.by_day()
        history = HistoryBusiness()
        decisions = history.decide(records, now.date(), existing, reports, targets_of)
        calendar = CalendarBusiness(self.holidays.dates())
        saved = [d for d in decisions if d.result != HistoryResult.SKIP]
        entries = [
            history.to_entry(
                d,
                existing.get((d.record.report_date, d.record.unit_code)),  # type: ignore[arg-type]
                now,
                access.username,
                calendar.is_rest_day(d.record.report_date),  # type: ignore[arg-type]
            )
            for d in saved
        ]
        if entries:
            self.entries.save_many(entries)
        per_day = Counter(entry.report_date for entry in entries)
        working_days = [day for day in sorted(per_day) if calendar.is_working_day(day)]
        if working_days:
            self.reports.save_many([history.history_report(reports.get(day), day) for day in working_days])  # BR-74
        self.logs.save_many(
            [
                ActionLog(
                    at=now, username=access.username, action=ActionType.HISTORY, report_date=day, detail=f"{count} dòng"
                )
                for day, count in sorted(per_day.items())
            ]
        )
        created = sum(1 for d in saved if d.result == HistoryResult.NEW)
        overwritten = len(saved) - created
        skipped = len(decisions) - len(saved)
        self.logger.info(
            "History %s saved: %s new, %s overwritten, %s skipped, %s reports",
            request.file.filename,
            created,
            overwritten,
            skipped,
            len(working_days),
        )
        return HistoryCommitResponse(
            message=f"Đã lưu {created} dòng mới, ghi đè {overwritten} dòng, bỏ qua {skipped} dòng lỗi.",
            created=created,
            overwritten=overwritten,
            skipped=skipped,
        )
