"""Fix 2026-12-07: a TCDN costing file with "Chi phí phát sinh" lost its "Tiêu Hao Nhuộm" (E41).

EF15690111 (TOYOBO): E41 = 4%, row 111 = "TC211 20g/l; 20 m/min" with its cost items. The import read F90 (the
"Tiêu hao (%)" cell of the standard process row, empty) so the draft had 0% and too few greige metres (BR-17: with an
extra cost the TCDN loss is the process loss typed by sales)."""

from decimal import Decimal

from backend.features.woven_costing.repositories.costsheet_repository import CostsheetRepository
from backend.features.woven_costing.services.create_costsheet_from_excel_service import (
    CreateCostsheetFromExcelService,
)
from backend.features.woven_costing.tests.helpers import SALES_FS1, TODAY, as_user, seed_master
from backend.features.woven_costing.tests.test_costsheet_import_20261202 import _cells, _request

D = Decimal
EXTRA = {"D86": None, "G86": None, "D111": "TC211 20g/l; 20 m/min", "U111": 7802, "V111": 2169.2, "W111": 761.09}


def _create(**changes: object):  # type: ignore[no-untyped-def]
    seed_master()
    with as_user(SALES_FS1):
        made = CreateCostsheetFromExcelService(today=TODAY).handle(_request(_cells(**changes)))
    sheet = CostsheetRepository().get(made.costsheet_id)
    assert sheet is not None
    return sheet


def test_extra_cost_takes_the_dye_loss_of_the_file() -> None:
    sheet = _create(**EXTRA, E41=0.04)
    assert sheet.tcdn_dyeing.extra_cost is not None
    assert sheet.tcdn_dyeing.extra_cost_loss_rate == D("0.04")
    assert sheet.result.dye_loss_rate == D("0.04")  # BR-17: used for the greige metres


def test_without_extra_cost_the_loss_stays_the_apps() -> None:
    sheet = _create(E41=0.07)  # poly / White chosen, no extra cost: standard loss of the parameter set (BR-17)
    assert sheet.tcdn_dyeing.extra_cost is None and sheet.tcdn_dyeing.extra_cost_loss_rate is None
