"""Extension 2026-12-18: yarn price by sale form (BR-194, BR-42, BR-129, AC-246..AC-250)."""

from decimal import Decimal
from typing import Any

from backend.features.woven_costing.business.submission_business import SubmissionBusiness
from backend.features.woven_costing.repositories.costsheet_repository import CostsheetRepository
from backend.features.woven_costing.services.create_costsheet_from_excel_service import (
    CreateCostsheetFromExcelService,
)
from backend.features.woven_costing.tests.helpers import FABRIC, SALES_FS1, TODAY, as_user, seed_master
from backend.features.woven_costing.tests.test_costsheet_import_20261202 import _cells, _preview, _request

D = Decimal
NO_PRICE = {"E21": None, "E22": None, "E30": None}
PRICE_ERROR = "chưa có giá"


def _no_price_errors(result: Any) -> list[str]:
    return [e for e in result.errors if PRICE_ERROR in e]


def _create(cells: dict[str, Any]) -> Any:
    with as_user(SALES_FS1):
        made = CreateCostsheetFromExcelService(today=TODAY).handle(_request(cells))
    return CostsheetRepository().get(made.costsheet_id)


# ---- AC-246: Vải Nhuộm without yarn prices creates a draft ----------------------------------------------------------
def test_ac246_dyed_file_without_yarn_price_creates_a_draft() -> None:
    seed_master()
    cells = _cells(H5="Vải Nhuộm", H6=25234.56, **NO_PRICE)
    result = _preview(cells)
    assert _no_price_errors(result) == [] and result.errors == [] and result.can_create
    sheet = _create(cells)
    assert sheet is not None and sheet.sale_form.value == "Vải Nhuộm"
    assert sheet.greige_buy_price == D("25234.56") and sheet.result.calculated
    assert [y.price_input for y in sheet.yarn_lines] == [None, None, None]


# ---- AC-247: Vải Nhuộm / Gia công nhuộm ignore the yarn table of the file --------------------------------------------
def test_ac247_no_yarn_forms_ignore_the_yarn_table() -> None:
    seed_master()
    empty = {"B21": None, "D21": None, "F21": None, "D22": None, "F22": None, "B30": None, "D30": None, "F30": None}
    for form in ("Vải Nhuộm", "Gia công nhuộm"):
        for cells in (_cells(H5=form, H6=25000, **NO_PRICE, **empty), _cells(H5=form, H6=25000, D30="DTY 300D/96F/1")):
            result = _preview(cells)
            assert not any("Dòng sợi" in e or PRICE_ERROR in e for e in result.errors), (form, result.errors)
            assert result.can_create, (form, result.errors)
    sheet = _create(_cells(H5="Gia công nhuộm", **NO_PRICE, **empty))
    assert sheet is not None and len(sheet.yarn_lines) == 3  # the yarn lines of the fabric code
    assert all(y.price_input is None for y in sheet.yarn_lines)  # the prices of the file are not taken


# ---- AC-248: Gia công dệt checks the yarn names, not the prices ------------------------------------------------------
def test_ac248_weaving_job_checks_names_not_prices() -> None:
    seed_master()
    result = _preview(_cells(H5="Gia công dệt", **NO_PRICE))
    assert _no_price_errors(result) == [] and result.can_create
    result = _preview(_cells(H5="Gia công dệt", D30="DTY 300D/96F/1", **NO_PRICE))
    assert f'Dòng sợi WEFT: mã vải {FABRIC} có sợi "DTY 150D/48F/1 SIM" nhưng file không có.' in result.errors
    assert _no_price_errors(result) == [] and not result.can_create


# ---- AC-249: Vải Nhuộm submits without yarn price, not without greige price -----------------------------------------
def test_ac249_dyed_submit_needs_greige_not_yarn_price() -> None:
    seed_master()
    sheet = _create(_cells(H5="Vải Nhuộm", H6=25000, **NO_PRICE))
    assert sheet is not None
    missing = SubmissionBusiness().missing_data(sheet)
    assert not any("giá sợi" in m for m in missing) and "giá vải mộc mua ngoài" not in missing
    no_greige = sheet.model_copy(update={"greige_buy_price": None})
    assert "giá vải mộc mua ngoài" in SubmissionBusiness().missing_data(no_greige)
    old = sheet.model_copy(update={"yarn_lines": [y.model_copy(update={"price_input": D(50000),
                                                                       "price_entered_on": TODAY.replace(year=2025)})
                                                  for y in sheet.yarn_lines]})  # fmt: skip
    assert SubmissionBusiness().expired_prices(old, TODAY, set(), 5) == []  # BR-194: no price age on Vải Nhuộm


# ---- AC-250: Mộc / Vải Thành Phẩm unchanged ------------------------------------------------------------------------
def test_ac250_greige_and_finished_still_need_yarn_prices() -> None:
    seed_master()
    for form in ("Mộc", "Vải Thành Phẩm"):
        result = _preview(_cells(H5=form, E22=None))
        assert 'Ô E22: sợi "DTY 75D/36F/1 HIM" chưa có giá.' in result.errors, form
        assert not result.can_create
    sheet = _create(_cells())
    assert sheet is not None and sheet.sale_form.value == "Vải Thành Phẩm"
    no_price = sheet.model_copy(update={"yarn_lines": [sheet.yarn_lines[0].model_copy(update={"price_input": None}),
                                                       *sheet.yarn_lines[1:]]})  # fmt: skip
    assert "giá sợi (TC 34/1 (65/35))" in SubmissionBusiness().missing_data(no_price)


# ---- AC-251: Vải Nhuộm submits without Se lines / Hồ choice (BR-194 d) ----------------------------------------------
def _bare_weaving(sheet: Any) -> Any:
    """Twisted + sized yarns, but no Se line and no Hồ material / Mắc phân băng."""
    lines = [y.model_copy(update={"is_twisted": True, "is_sized": True}) for y in sheet.yarn_lines]
    weaving = sheet.weaving.model_copy(update={"size_material": "", "warping_band": ""})
    return sheet.model_copy(update={"yarn_lines": lines, "twist_lines": [], "weaving": weaving})


def test_ac251_dyed_submit_needs_no_twist_or_size() -> None:
    seed_master()
    dyed = _create(_cells(H5="Vải Nhuộm", H6=25000, **NO_PRICE))
    assert dyed is not None
    missing = SubmissionBusiness().missing_data(_bare_weaving(dyed))
    assert "dòng Se" not in missing and not any("nguyên liệu hồ" in m for m in missing)
    finished = _create(_cells())
    assert finished is not None
    missing = SubmissionBusiness().missing_data(_bare_weaving(finished))
    assert "dòng Se" in missing and "nguyên liệu hồ hoặc Mắc phân băng (Có / Không)" in missing
