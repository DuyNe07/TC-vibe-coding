"""Extension 2026-11-30: BR-20 singeing (bấm đốt) - time = 1 / (speed x spindles x E / 9 000 000) min/kg, no division by
the efficiency; speed and spindles come from the row "BẤM ĐỐT - CARBON" of the norm set of the costing date (AC-101,
AC-102). Numbers of the Excel file "EF2551 TEST ROLL - TCDN (Official) 2026 07 01" (sheet DM Se 2025, row 3 and 4)."""

from datetime import date
from decimal import Decimal

from backend.features.woven_costing.business.costing_business import CostingBusiness
from backend.features.woven_costing.business.costsheet_business import CostsheetBusiness
from backend.features.woven_costing.business.norm_lookup_business import NormLookupBusiness
from backend.features.woven_costing.business.twist_business import TwistBusiness
from backend.features.woven_costing.constants import STAGE_SINGEING
from backend.features.woven_costing.models.costing_context import CostingContext
from backend.features.woven_costing.models.costing_data import CostingData
from backend.features.woven_costing.models.costsheet_input import TwistLine
from backend.features.woven_costing.models.enums import FiberSystem
from backend.features.woven_costing.models.norm_set import NormTables, initial_norm_set, initial_tables
from backend.features.woven_costing.models.parameter_set import ParameterValues
from backend.features.woven_costing.tests.test_ac09_real_costsheets import CASES_20261208 as CASES

# 2026-12-08: CASES = the AC-09 numbers with the B/C formula of Excel 2026 12 08 (BR-27)

D = Decimal
CB_LINE = TwistLine(direction="Dọc", fiber_system=FiberSystem.FILAMENT, count="75D + CB", twist=400)
PLAIN_LINE = TwistLine(direction="Dọc", fiber_system=FiberSystem.FILAMENT, count="75D", twist=600)


def _tables(speed: int) -> NormTables:
    base = initial_tables()
    rates = [r.model_copy(update={"speed": D(speed)}) if r.stage == STAGE_SINGEING else r for r in base.minute_rates]
    return base.model_copy(update={"minute_rates": rates})


def _norm(line: TwistLine, speed: int) -> Decimal:
    found = TwistBusiness().twist_norm(line, NormLookupBusiness(_tables(speed)))
    assert found is not None
    return found.total


def test_ac101_singeing_follows_the_norm_set_speed() -> None:
    """AC-101: speed 350 -> 21.765,7 đ/kg like the file (9,667 min/kg, no efficiency); speed 300 -> 22.847 đ/kg."""
    assert abs(_norm(CB_LINE, 350) - D("21765.7")) <= 1
    assert abs(_norm(CB_LINE, 300) - D("22847")) <= 1
    assert abs(_norm(PLAIN_LINE, 350) - D("22626")) <= 1  # no CB: no singeing
    assert _norm(PLAIN_LINE, 300) == _norm(PLAIN_LINE, 350)
    lookup = NormLookupBusiness(_tables(350))
    converted = lookup.twist_converted("75D + CB")
    assert converted == 95
    rates = next(r for r in initial_tables().minute_rates if r.stage == STAGE_SINGEING).rates.total
    singeing = TwistBusiness().singeing(converted, lookup).total
    assert abs(singeing / rates - D("9.667")) <= D("0.001")  # minutes per kg, not divided by 61,83 %


def test_ac102_older_costing_date_keeps_the_old_norm_set() -> None:
    """AC-102 (BR-62): a costing date before the new set uses the old speed; the 4 AC-09 costsheets do not change."""
    old = initial_norm_set()
    new = old.model_copy(update={"norm_set_code": "DM-20261130-01", "effective_from": date(2026, 11, 30),
                                 "tables": _tables(350)})  # fmt: skip
    data = CostingData(norm_sets=[old, new])
    business = CostsheetBusiness()
    assert business.norm_set_on(data, date(2026, 11, 29)).norm_set_code == old.norm_set_code
    assert business.norm_set_on(data, date(2026, 11, 30)).norm_set_code == "DM-20261130-01"
    for name, sheet, gp, op in CASES:
        result = CostingBusiness().calculate(
            CostingContext(costsheet=sheet, tables=old.tables, params=ParameterValues())
        )
        assert result.calculated, name
        assert abs(result.gp_pct * 100 - D(gp)) <= D("0.04"), (name, result.gp_pct)  # old set: singeing at 400
        assert abs(result.op_pct * 100 - D(op)) <= D("0.04"), (name, result.op_pct)
