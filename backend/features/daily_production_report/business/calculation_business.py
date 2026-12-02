"""Calculated numbers of 4.2b (BR-20..BR-28) and the targets of a date (BR-21, BR-61).

``calculate`` returns one flat dict of metrics per unit: the entered cells, ``target__<cell>`` /
``pct__<cell>`` for the cells that have a target / percentage, and named totals (``pct_total``, ``mo_8h``...).
"""

from collections.abc import Iterable
from datetime import date
from decimal import Decimal

from backend.core.base import BaseBusiness
from backend.features.daily_production_report.business.number_text import round_half_up
from backend.features.daily_production_report.constants import (
    FIRST_DAY,
    SEWING_HCM_UNITS,
    SPINNING_UNITS,
    TARGET_ITEMS,
    UNIT_FIELDS,
)
from backend.features.daily_production_report.models.dyeing_monthly_plan import DyeingMonthlyPlan
from backend.features.daily_production_report.models.enums import UnitCode
from backend.features.daily_production_report.models.fixed_target import FixedTarget

Metrics = dict[str, Decimal | None]
HUNDRED = Decimal(100)
DYEING_DAILY_ITEMS = {
    "daily_dyeing_kg": "dyeing_total_kg",
    "daily_presetting_kg": "presetting_total_kg",
    "daily_finishing_kg": "finishing_total_kg",
    "daily_inbound_kg": "inbound_total_kg",
}


def percent(actual: Decimal | None, target: Decimal | None) -> Decimal | None:
    """BR-20: actual / target x 100; no target or target 0 -> None (shown "-")."""
    if actual is None or target is None or target == 0:
        return None
    return actual / target * HUNDRED


def total(*values: Decimal | None) -> Decimal | None:
    present = [value for value in values if value is not None]
    return sum(present, Decimal(0)) if present else None


def minus(left: Decimal | None, right: Decimal | None) -> Decimal | None:
    return None if left is None or right is None else left - right


class CalculationBusiness(BaseBusiness[Metrics]):
    # ---- targets ----
    def fixed_targets(self, unit_code: UnitCode, day: date, stored: Iterable[FixedTarget]) -> Metrics:
        """BR-61: value of the row with the greatest effective_from <= day; initial values from 2026-01-01."""
        rows: dict[tuple[str, date], Decimal] = {
            (item.item_code, FIRST_DAY): item.default for item in TARGET_ITEMS if item.unit_code == unit_code
        }
        for row in stored:
            if row.unit_code == unit_code:
                rows[(row.item_code, row.effective_from)] = row.value
        result: dict[str, tuple[date, Decimal]] = {}
        for (item_code, effective_from), value in rows.items():
            if effective_from <= day and (item_code not in result or result[item_code][0] < effective_from):
                result[item_code] = (effective_from, value)
        return {item_code: value for item_code, (_, value) in result.items()}

    def dyeing_daily_targets(self, plan: DyeingMonthlyPlan | None) -> Metrics:
        """BR-21: monthly total / working days, rounded to the kg (0.5 up). No plan -> no targets."""
        if plan is None or plan.working_days <= 0:
            return {}
        return {
            key: round_half_up(getattr(plan, attr) / plan.working_days, 0) for key, attr in DYEING_DAILY_ITEMS.items()
        }

    def targets(
        self, unit_code: UnitCode, day: date, stored: Iterable[FixedTarget], plan: DyeingMonthlyPlan | None
    ) -> Metrics:
        """Targets used for one unit and day: fixed targets (BR-61) + Nhuộm HCM daily targets (BR-21)."""
        result = self.fixed_targets(unit_code, day, stored)
        if unit_code == UnitCode.DYE_HCM:
            result.update(self.dyeing_daily_targets(plan))
        return result

    # ---- metrics ----
    def calculate(self, unit_code: UnitCode, values: Metrics, targets: Metrics) -> Metrics:
        """BR-20..BR-28 for one unit (values may be empty: targets are still returned)."""
        cells = {field.field: values.get(field.field) for field in UNIT_FIELDS[unit_code]}
        metrics: Metrics = dict(cells)
        for field in UNIT_FIELDS[unit_code]:
            if field.target_item is not None:
                target = targets.get(field.target_item)
                metrics[f"target__{field.field}"] = target
                metrics[f"pct__{field.field}"] = percent(cells[field.field], target)
        calculator = {
            UnitCode.KNIT_HCM: self._knitting_hcm,
            UnitCode.WEAVING: self._weaving,
            UnitCode.DYE_HCM: self._dyeing_hcm,
            UnitCode.SEW_XM1VL: self._sewing_vl,
            UnitCode.DYE_DN: self._dyeing_dn,
        }.get(unit_code)
        if unit_code in SEWING_HCM_UNITS:
            calculator = self._sewing_hcm
        elif unit_code in SPINNING_UNITS:
            calculator = self._spinning
        if calculator is not None:
            metrics.update(calculator(cells, targets, metrics))
        return metrics

    def _knitting_hcm(self, cells: Metrics, targets: Metrics, metrics: Metrics) -> Metrics:
        """BR-20: totals of the 3 outputs; Total Knitting machines = Single + Double (no Yoko)."""
        keys = ("inside_sale_kg", "inside_processing_kg", "outside_kg")
        target_total = total(*(metrics[f"target__{key}"] for key in keys))
        actual_total = total(*(cells[key] for key in keys))
        mc_knitting = total(targets.get("mc_single"), targets.get("mc_double"))
        run_knitting = total(cells["single_running"], cells["double_running"])
        return {
            "target_total": target_total,
            "actual_total": actual_total,
            "pct_total": percent(actual_total, target_total),
            "mc_knitting": mc_knitting,
            "run_knitting": run_knitting,
            "pct_knitting": percent(run_knitting, mc_knitting),
        }

    def _weaving(self, cells: Metrics, targets: Metrics, metrics: Metrics) -> Metrics:
        """BR-20: % achieve, % machines, % A grade."""
        return {"pct__a_grade_m": percent(cells["a_grade_m"], cells["output_m"])}

    def _dyeing_hcm(self, cells: Metrics, targets: Metrics, metrics: Metrics) -> Metrics:
        """BR-21 daily targets, BR-23 % inbound, BR-24 tenter ratio."""
        result: Metrics = {}
        for cell, item in (
            ("dyeing_kg", "daily_dyeing_kg"),
            ("presetting_kg", "daily_presetting_kg"),
            ("finishing_kg", "daily_finishing_kg"),
        ):
            result[f"target__{cell}"] = targets.get(item)
            result[f"pct__{cell}"] = percent(cells[cell], targets.get(item))
        inbound_total = total(cells["inbound_sales_kg"], cells["inbound_processing_kg"])
        result["inbound_total"] = inbound_total
        result["target__inbound_sales_kg"] = targets.get("daily_inbound_kg")
        result["pct__inbound_sales_kg"] = self.inbound_percent(inbound_total, targets.get("daily_inbound_kg"))
        result["tenter_ratio"] = self.tenter_ratio(cells["presetting_kg"], cells["finishing_kg"], cells["dyeing_kg"])
        return result

    def inbound_percent(self, inbound_total: Decimal | None, daily_target: Decimal | None) -> Decimal | None:
        """BR-23: (Sales order + Processing order) / daily inbound target x 100."""
        return percent(inbound_total, daily_target)

    def tenter_ratio(
        self, presetting: Decimal | None, finishing: Decimal | None, dyeing: Decimal | None
    ) -> Decimal | None:
        """BR-24: (pre-setting + finishing) / dyeing x 100; dyeing 0 -> None."""
        if presetting is None or finishing is None:
            return None
        return percent(presetting + finishing, dyeing)

    def mo_8h(self, mo_full_day: Decimal | None, hours: Decimal | None) -> Decimal | None:
        """BR-25: MO full day x 8 / working hours, rounded to 2 decimals."""
        if mo_full_day is None or hours is None or hours == 0:
            return None
        return round_half_up(mo_full_day * 8 / hours, 2)

    def _sewing_line(self, cells: Metrics, prefix: str) -> Metrics:
        """BR-25 MO 8h and % MO, BR-26 efficiency of one line group."""
        mo = self.mo_8h(cells[f"{prefix}mo_full_day_usd"], cells[f"{prefix}working_hours"])
        return {
            f"{prefix}mo_8h": mo,
            f"{prefix}pct_mo": percent(mo, cells["target_mo_8h_usd"]),
            f"target__{prefix}output_pcs": cells[f"{prefix}output_target_pcs"],
            f"pct__{prefix}output_pcs": percent(cells[f"{prefix}output_pcs"], cells[f"{prefix}output_target_pcs"]),
        }

    def _cutting(self, cells: Metrics) -> Metrics:
        """BR-27: % cutting = actual / target; empty or 0 target -> None."""
        return {
            "target__cutting_actual_pcs": cells["cutting_target_pcs"],
            "pct__cutting_actual_pcs": percent(cells["cutting_actual_pcs"], cells["cutting_target_pcs"]),
            "target__target_mo_8h_usd": cells["target_mo_8h_usd"],
        }

    def _sewing_hcm(self, cells: Metrics, targets: Metrics, metrics: Metrics) -> Metrics:
        return {**self._sewing_line(cells, ""), **self._cutting(cells)}

    def _sewing_vl(self, cells: Metrics, targets: Metrics, metrics: Metrics) -> Metrics:
        """XM1 VL: each line group with its own MO / hours and the common MO 8h target; one cutting number."""
        return {
            **self._sewing_line(cells, "old_"),
            **self._sewing_line(cells, "new_"),
            **self._cutting(cells),
            "old_lines": targets.get("old_lines"),
            "new_lines": targets.get("new_lines"),
        }

    def _spinning(self, cells: Metrics, targets: Metrics, metrics: Metrics) -> Metrics:
        """BR-28: running = total - closed (each machine type); % inbound achieved."""
        return {
            "mc_spinning": targets.get("mc_spinning"),
            "mc_mvs": targets.get("mc_mvs"),
            "run_spinning": minus(targets.get("mc_spinning"), cells["spinning_closed"]),
            "run_mvs": minus(targets.get("mc_mvs"), cells["mvs_closed"]),
        }

    def _dyeing_dn(self, cells: Metrics, targets: Metrics, metrics: Metrics) -> Metrics:
        """BR-20: % dyeing / inspection / inbound against capacity; defect target shown in the row title."""
        return {"target_defect_pct": targets.get("target_defect_pct")}
