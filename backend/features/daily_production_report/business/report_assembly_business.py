"""Gathers the numbers of the 11 units of one day for the report (UC-08, UC-13, UC-14; BR-55..BR-57)."""

from collections.abc import Iterable, Mapping
from datetime import date

from backend.core.base import BaseBusiness
from backend.features.daily_production_report.business.calculation_business import CalculationBusiness
from backend.features.daily_production_report.business.report_business import ReportBusiness
from backend.features.daily_production_report.constants import SECTION_NAMES, UNITS
from backend.features.daily_production_report.models.daily_report import DailyReport
from backend.features.daily_production_report.models.dyeing_monthly_plan import DyeingMonthlyPlan
from backend.features.daily_production_report.models.enums import EntryStatus, ReportStatus, UnitCode
from backend.features.daily_production_report.models.fixed_target import FixedTarget
from backend.features.daily_production_report.models.report_data import ReportTexts, UnitReportData
from backend.features.daily_production_report.models.unit_daily_entry import UnitDailyEntry

NOT_SUBMITTED = "Not submitted"
NO_DATA = "No data"
NO_PRODUCTION = "No production"


class ReportAssemblyBusiness(BaseBusiness[DailyReport]):
    def __init__(self) -> None:
        self.calculation = CalculationBusiness()
        self.report = ReportBusiness()

    def unit_state(self, entry: UnitDailyEntry | None, report: DailyReport | None) -> str:
        """UC-08: "Not submitted" (or "No data" in a history report), "No production", "" when numbers exist."""
        if entry is not None and entry.status == EntryStatus.NO_PRODUCTION:
            return NO_PRODUCTION
        if entry is not None and entry.has_numbers:
            return ""
        return NO_DATA if report is not None and report.status == ReportStatus.HISTORY else NOT_SUBMITTED

    def units(
        self,
        report_date: date,
        report: DailyReport | None,
        entries: Mapping[UnitCode, UnitDailyEntry],
        stored_targets: Iterable[FixedTarget],
        plan: DyeingMonthlyPlan | None,
    ) -> dict[UnitCode, UnitReportData]:
        stored = list(stored_targets)
        result = {}
        for unit in UNITS:
            entry = entries.get(unit.code)
            state = self.unit_state(entry, report)
            values = entry.values if entry is not None and not state else {}
            targets = self.calculation.targets(unit.code, report_date, stored, plan)
            metrics = self.calculation.calculate(unit.code, values, targets)
            result[unit.code] = UnitReportData(unit_code=unit.code, state=state, metrics=metrics)
        return result

    def texts(
        self,
        report_date: date,
        report: DailyReport | None,
        entries: Mapping[UnitCode, UnitDailyEntry],
        intro_template: str,
    ) -> ReportTexts:
        notes = self.report.section_notes(report, entries)
        return ReportTexts(
            subject=self.report.subject(report_date),
            intro=self.report.intro(intro_template, report_date),
            headings={number: self.report.heading(number, report_date) for number in SECTION_NAMES},
            notes={number: text for number, (text, _) in notes.items()},
            notes_edited={number: edited for number, (_, edited) in notes.items()},
        )
