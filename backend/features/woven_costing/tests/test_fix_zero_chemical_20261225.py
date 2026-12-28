"""Fix 2026-12-25: chemical price 0 of Santa / Bonding / Coating / Soaping (BR-25, BR-92, BR-166): a stage with 0 in the
NGC file is kept with its production cost, and a price of 0 is warned like an empty one."""

from decimal import Decimal
from typing import Any

import pytest

from backend.features.woven_costing.business.dyeing_tcdn_business import DyeingTcdnBusiness
from backend.features.woven_costing.models.costsheet_input import NamedCost, TcdnDyeingInput, TcdnStageInput
from backend.features.woven_costing.repositories.dyeing_job_repository import DyeingJobRepository
from backend.features.woven_costing.tests.test_ac09_real_costsheets import R2
from backend.features.woven_costing.tests.test_calculation import _context
from backend.features.woven_costing.tests.test_viec4_7_20261208 import (
    SONE_COST,
    TOLERANCE,
    _create,
    _ngc,
    _seed,
    _sone_row,
    _stage,
)

D = Decimal
PRICED = ("Santa", "Bonding", "Coating", "Soaping")


def _warning(name: str) -> str:
    return f"Thiếu giá hóa chất cho {name}: đang tính 0 (liên hệ TCDN)."


def _job(name: str, value: Any) -> Any:
    """The S-ONE line with only ``name`` among the four priced stages."""
    rows = _sone_row(11, "OC1", 7404) | {f"{_stage('Coating')}11": None, f"{_stage(name)}11": value}
    job = DyeingJobRepository().get(_create(_ngc(rows)).job_id)
    assert job is not None
    return job


def _stage_line(job: Any, name: str) -> Any:
    return next((c for c in job.result.lines[0].cost_lines if c.name == name), None)


@pytest.mark.parametrize("name", PRICED)
def test_zero_in_the_file_keeps_the_stage_and_warns(name: str) -> None:
    _seed()
    zero, priced, empty = _job(name, 0), _job(name, 500), _job(name, None)
    assert next(s.chemical_price for s in zero.lines[0].tcdn_dyeing.extra_stages if s.name == name) == 0
    line = _stage_line(zero, name)
    assert line.items.chemical == 0 and line.per_m > 0
    # same production cost, only the chemicals differ
    assert abs(_stage_line(priced, name).per_m - line.per_m - 500) <= TOLERANCE
    assert _warning(name) in [w.message for w in zero.result.warnings]
    assert _warning(name) not in [w.message for w in priced.result.warnings]
    assert _stage_line(empty, name) is None and _warning(name) not in [w.message for w in empty.result.warnings]


def test_zero_coating_costs_like_the_ngc_file_without_chemicals() -> None:
    """AC-76 numbers: the S-ONE line costs 4 860,52 with Coating chemicals 1 861."""
    _seed()
    assert abs(_job("Coating", 0).result.lines[0].cost_per_m - (SONE_COST - 1861)) <= TOLERANCE


@pytest.mark.parametrize("name", PRICED)
def test_costsheet_warns_a_zero_chemical_price(name: str) -> None:
    def outcome(price: Decimal | None) -> Any:
        tcdn = TcdnDyeingInput(dye_material="Poly", color_level="White",
                               extra_stages=[TcdnStageInput(name=name, chemical_price=price)])  # fmt: skip
        return DyeingTcdnBusiness(_context(R2, tcdn_dyeing=tcdn)).calculate(D("0.1"), D("5.7"))

    for price in (None, D(0)):
        found = outcome(price)
        assert next(x.per_m for x in found.lines if x.name == name) > 0
        warning = next(w for w in found.warnings if w.message == _warning(name))
        assert not warning.blocking  # a reminder only: the costsheet can still be sent for approval
    assert _warning(name) not in [w.message for w in outcome(D(500)).warnings]


def test_special_feature_at_zero_is_warned() -> None:
    def messages(amount: Decimal | None) -> list[str]:
        tcdn = TcdnDyeingInput(dye_material="Poly", color_level="White",
                               special_features=[NamedCost(name="UPF50+", amount=amount)])  # fmt: skip
        return [w.message for w in DyeingTcdnBusiness(_context(R2, tcdn_dyeing=tcdn)).calculate(D(0), D(5)).warnings]

    assert _warning("UPF50+") in messages(D(0)) and _warning("UPF50+") in messages(None)
    assert _warning("UPF50+") not in messages(D(868))
