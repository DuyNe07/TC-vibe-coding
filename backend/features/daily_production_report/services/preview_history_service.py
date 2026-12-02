"""UC-22: check a history file and show what would be saved (nothing is saved)."""

from collections.abc import Callable
from datetime import date, datetime
from decimal import Decimal

from backend.core.base import BaseService
from backend.features.daily_production_report.builders.history_records_builder import HistoryRecordsBuilder
from backend.features.daily_production_report.business.access_business import AccessBusiness
from backend.features.daily_production_report.business.calculation_business import CalculationBusiness
from backend.features.daily_production_report.business.calendar_business import vietnam_now
from backend.features.daily_production_report.business.file_rules import ExcelFileRule
from backend.features.daily_production_report.business.history_business import HistoryBusiness
from backend.features.daily_production_report.constants import UNIT_BY_CODE
from backend.features.daily_production_report.dto.history_dto import (
    HistoryFileRequest,
    HistoryPreviewResponse,
    HistoryResultRowDTO,
)
from backend.features.daily_production_report.models.enums import HistoryResult, UnitCode
from backend.features.daily_production_report.repositories.daily_report_repository import DailyReportRepository
from backend.features.daily_production_report.repositories.dyeing_plan_repository import DyeingPlanRepository
from backend.features.daily_production_report.repositories.fixed_target_repository import FixedTargetRepository
from backend.features.daily_production_report.repositories.unit_daily_entry_repository import (
    UnitDailyEntryRepository,
)


class PreviewHistoryService(BaseService[HistoryFileRequest, HistoryPreviewResponse]):
    def __init__(self, clock: Callable[[], datetime] | None = None) -> None:
        self.clock = clock or vietnam_now
        self.entries = UnitDailyEntryRepository()
        self.reports = DailyReportRepository()
        self.targets = FixedTargetRepository()
        self.plans = DyeingPlanRepository()

    def execute(self, request: HistoryFileRequest) -> HistoryPreviewResponse:
        access_business = AccessBusiness()
        access_business.ensure_approver(access_business.access_from(self.current_user))
        ExcelFileRule().check(request.file)  # BR-70
        records = HistoryRecordsBuilder(request.file_kind, request.file, request.year).build()
        stored_targets = self.targets.list_all()
        plans = {plan.month: plan for plan in self.plans.list_all()}
        calculation = CalculationBusiness()

        def targets_of(unit: UnitCode, day: date) -> dict[str, Decimal | None]:
            return calculation.targets(unit, day, stored_targets, plans.get(f"{day:%Y-%m}"))

        decisions = HistoryBusiness().decide(
            records, self.clock().date(), self.entries.by_key(), self.reports.by_day(), targets_of
        )
        rows = [
            HistoryResultRowDTO(
                unit_name=UNIT_BY_CODE[d.record.unit_code].name,
                report_date=d.record.report_date,
                result=d.result.value,
                reason=d.reason,
            )
            for d in decisions
        ]
        days = [d.record.report_date for d in decisions if d.record.report_date is not None]
        count = {result: sum(1 for d in decisions if d.result == result) for result in HistoryResult}
        self.logger.info(
            "History preview %s (%s): %s rows, %s new, %s overwrite, %s skipped",
            request.file.filename,
            request.file_kind.value,
            len(rows),
            count[HistoryResult.NEW],
            count[HistoryResult.OVERWRITE],
            count[HistoryResult.SKIP],
        )
        return HistoryPreviewResponse(
            rows=rows,
            total=len(rows),
            new=count[HistoryResult.NEW],
            overwrite=count[HistoryResult.OVERWRITE],
            errors=count[HistoryResult.SKIP],
            date_from=min(days, default=None),
            date_to=max(days, default=None),
        )
