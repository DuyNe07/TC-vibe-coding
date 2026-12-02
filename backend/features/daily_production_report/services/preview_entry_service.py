"""UC-25: recalculate targets, percentages and breached thresholds of the numbers being typed (nothing saved)."""

from backend.core.base import BaseService
from backend.features.daily_production_report.builders.entry_rows_builder import EntryRowsBuilder
from backend.features.daily_production_report.business.access_business import AccessBusiness
from backend.features.daily_production_report.business.calculation_business import CalculationBusiness
from backend.features.daily_production_report.business.entry_business import EntryBusiness
from backend.features.daily_production_report.business.threshold_business import ThresholdBusiness
from backend.features.daily_production_report.dto.entry_dto import PreviewEntryRequest, PreviewEntryResponse
from backend.features.daily_production_report.repositories.dyeing_plan_repository import DyeingPlanRepository
from backend.features.daily_production_report.repositories.fixed_target_repository import FixedTargetRepository
from backend.features.daily_production_report.repositories.note_threshold_repository import NoteThresholdRepository


class PreviewEntryService(BaseService[PreviewEntryRequest, PreviewEntryResponse]):
    def __init__(self) -> None:
        self.targets = FixedTargetRepository()
        self.plans = DyeingPlanRepository()
        self.thresholds = NoteThresholdRepository()
        self.calculation = CalculationBusiness()
        self.threshold = ThresholdBusiness()

    def execute(self, request: PreviewEntryRequest) -> PreviewEntryResponse:
        unit = AccessBusiness.unit_of(request.unit_code)
        day = request.report_date
        values = EntryBusiness().clean_values(unit, request.values)
        targets = self.calculation.targets(unit, day, self.targets.list_all(), self.plans.by_month(f"{day:%Y-%m}"))
        metrics = self.calculation.calculate(unit, values, targets)
        breaches = self.threshold.breaches(unit, metrics, self.threshold.settings(self.thresholds.list_all()))
        self.logger.info("Preview %s %s: %s breaches", unit.value, day, len(breaches))
        return PreviewEntryResponse(
            rows=EntryRowsBuilder(unit, metrics, {b.metric for b in breaches}).build(),
            breaches=[b.message for b in breaches],
        )
