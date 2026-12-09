"""Extension 2026-12-08: B/C liquidation of the fabric really sold (BR-27) and the tax (%) of every yarn line (BR-160),
AC-181..AC-188."""

from decimal import Decimal

import pytest

from backend.features.woven_costing.builders.costsheet_response_builder import CostsheetResponseBuilder
from backend.features.woven_costing.builders.demand_chain_builder import DemandChainBuilder
from backend.features.woven_costing.business.costing_business import CostingBusiness
from backend.features.woven_costing.business.pricing_business import PricingBusiness
from backend.features.woven_costing.dto.costsheet_dto import YarnLineInputDTO
from backend.features.woven_costing.exceptions import CostsheetValidationError
from backend.features.woven_costing.models.costing_context import CostingContext
from backend.features.woven_costing.models.costsheet import Costsheet
from backend.features.woven_costing.models.costsheet_view import CostsheetView
from backend.features.woven_costing.models.enums import Currency, SaleForm
from backend.features.woven_costing.models.parameter_set import ParameterValues
from backend.features.woven_costing.repositories.costsheet_repository import CostsheetRepository
from backend.features.woven_costing.services.calculate_costsheet_service import CalculateCostsheetService
from backend.features.woven_costing.services.create_costsheet_from_excel_service import (
    CreateCostsheetFromExcelService,
)
from backend.features.woven_costing.services.create_costsheet_service import CreateCostsheetService
from backend.features.woven_costing.tests.helpers import (
    SALES_FS1,
    TODAY,
    as_user,
    create_request,
    full_input,
    seed_master,
)
from backend.features.woven_costing.tests.test_ac09_real_costsheets import R1, R3, _tables
from backend.features.woven_costing.tests.test_costsheet_import_20261202 import _cells, _preview, _request

D = Decimal
TOLERANCE = D("0.000001")


def _calc(sheet: Costsheet, **params: Decimal):
    context = CostingContext(costsheet=sheet, tables=_tables(), params=ParameterValues(**params))
    return CostingBusiness().calculate(context)


# ---- BR-27 B/C liquidation ----------------------------------------------------------------------------------------
def test_ac181_bc_only_counts_the_fabric_really_sold() -> None:
    """10 000 m, dyeing loss 4 %, shrinkage 8 %, B/C greige 5 %, B/C finished 4 %, B/C price 5 000 đ/m."""
    finished_needed = D(10000) / (1 - D("0.04"))
    greige_m = finished_needed / (1 - D("0.04")) / (1 - D("0.08")) / (1 - D("0.05"))
    pricing = PricingBusiness()
    meters = pricing.bc_meters(greige_m, D("0.05"), finished_needed, D(10000), dyed=False)
    assert round(meters, 1) == D("1037.4")
    money = pricing.bc_liquidation(meters, ParameterValues(bc_fabric_price=D(5000)))
    assert round(money) == D(5187079)
    # before: (greige - finished needed) + (finished needed - order) = greige - order, ~2 415 m
    assert greige_m - D(10000) > 2 * meters


def test_ac182_costsheet_uses_the_new_bc_meters() -> None:
    r = _calc(R3)
    expected = r.greige_meters * r.greige_bc_rate + (r.finished_meters_needed - D(5000))
    assert abs(r.bc_meters - expected) <= TOLERANCE
    assert abs(r.bc_liquidation - expected * ParameterValues().bc_fabric_price) <= TOLERANCE


def test_ac183_dyed_fabric_has_only_the_finished_bc() -> None:
    sheet = R3.model_copy(update={"sale_form": SaleForm.DYED, "greige_buy_price": D(21000)})
    r = _calc(sheet)
    assert abs(r.bc_meters - (r.finished_meters_needed - D(5000))) <= TOLERANCE


@pytest.mark.parametrize("form", [SaleForm.WEAVING_JOB, SaleForm.DYEING_JOB])
def test_ac184_job_forms_have_no_bc(form: SaleForm) -> None:
    r = _calc(R3.model_copy(update={"sale_form": form}))
    assert r.bc_meters == 0 and r.bc_liquidation == 0


def test_ac185_bc_price_zero_gives_no_liquidation() -> None:
    r = _calc(R3, bc_fabric_price=D(0))
    assert r.bc_meters > 0 and r.bc_liquidation == 0


def test_older_result_without_bc_meters_still_shows_the_chain() -> None:
    """Results stored before 2026-12-08 have no B/C meters: the chain shows greige m - order m as before."""
    r = _calc(R1).model_copy(update={"bc_meters": None})
    steps = {s.step: s for s in DemandChainBuilder(R1.model_copy(update={"result": r})).build()}
    assert steps["Thanh lý B/C (trừ)"].meters == r.greige_meters - R1.order_meters


# ---- BR-160 tax per yarn line -------------------------------------------------------------------------------------
def test_ac186_tax_is_added_to_the_yarn_purchase() -> None:
    base = _calc(R3)
    lines = [R3.yarn_lines[0].model_copy(update={"tax_rate": D("0.10")}), *R3.yarn_lines[1:]]
    taxed = _calc(R3.model_copy(update={"yarn_lines": lines}))
    first, before = taxed.yarn_lines[0], base.yarn_lines[0]
    assert abs(first.tax_amount - first.yarn_kg * D(78300) * D("0.10")) <= TOLERANCE
    assert abs(first.amount - before.amount - first.tax_amount) <= TOLERANCE
    assert all(line.tax_amount == 0 for line in taxed.yarn_lines[1:])
    assert taxed.yarn_tax_total == first.tax_amount
    assert abs(taxed.yarn_total - base.yarn_total - first.tax_amount) <= TOLERANCE
    view = CostsheetResponseBuilder(
        R3.model_copy(update={"yarn_lines": lines, "result": taxed}), CostsheetView()
    ).build()
    assert view.yarn_lines[0].tax_rate == D("0.10") and view.yarn_lines[0].tax_amount == first.tax_amount
    chain = {s.step: s for s in view.result.demand_chain}
    assert "trong đó thuế" in chain["Chi phí Sợi"].losses


def test_ac186_weaving_job_has_no_yarn_tax() -> None:
    lines = [y.model_copy(update={"tax_rate": D("0.10")}) for y in R3.yarn_lines]
    r = _calc(R3.model_copy(update={"yarn_lines": lines, "sale_form": SaleForm.WEAVING_JOB}))
    assert r.yarn_tax_total == 0 and all(line.tax_amount == 0 for line in r.yarn_lines)


def test_ac187_tax_of_100_percent_is_refused() -> None:
    seed_master()
    with as_user(SALES_FS1):
        sheet = CreateCostsheetService(today=TODAY).handle(create_request())
        request = full_input(sheet)
        typed = [y.model_copy(update={"tax_rate": D(1)}) if i == 0 else y for i, y in enumerate(request.yarn_lines)]
        with pytest.raises(CostsheetValidationError) as error:
            CalculateCostsheetService(today=TODAY).handle(request.model_copy(update={"yarn_lines": typed}))
    name = sheet.yarn_lines[0].yarn_name
    assert str(error.value) == f"Thuế (%) của sợi {name} phải từ 0 đến dưới 100."


def test_ac187_tax_is_kept_and_old_lines_are_zero() -> None:
    seed_master()
    with as_user(SALES_FS1):
        sheet = CreateCostsheetService(today=TODAY).handle(create_request())
        assert all(y.tax_rate == 0 for y in sheet.yarn_lines)
        request = full_input(sheet)
        typed = [
            YarnLineInputDTO(**(y.model_dump() | {"tax_rate": D("0.08")})) if i == 0 else y
            for i, y in enumerate(request.yarn_lines)
        ]
        result = CalculateCostsheetService(today=TODAY).handle(request.model_copy(update={"yarn_lines": typed}))
    assert result.yarn_lines[0].tax_rate == D("0.08") and result.yarn_lines[0].tax_amount > 0
    assert result.yarn_lines[1].tax_rate == 0 and result.yarn_lines[1].tax_amount == 0
    assert result.yarn_lines[0].price_currency == Currency.USD


# ---- BR-128 b: column N of the 2026 12 08 templates ---------------------------------------------------------------
def test_ac188_import_reads_the_tax_column() -> None:
    seed_master()
    cells = _cells(N19="Thuế (%)", N21=0.05)
    preview = _preview(cells)
    assert preview.errors == []
    assert [y.tax_rate for y in preview.yarns][:2] == [D("0.05"), D(0)]
    with as_user(SALES_FS1):
        made = CreateCostsheetFromExcelService(today=TODAY).handle(_request(cells))
    sheet = CostsheetRepository().get(made.costsheet_id)
    assert sheet is not None
    assert sheet.yarn_lines[0].tax_rate == D("0.05") and sheet.result.yarn_lines[0].tax_amount > 0
    assert sheet.yarn_lines[1].tax_rate == 0


def test_ac188_old_template_without_tax_imports_zero() -> None:
    seed_master()
    preview = _preview(_cells())
    assert preview.errors == [] and all(y.tax_rate == 0 for y in preview.yarns)


def test_ac188_wrong_tax_in_the_file_is_an_error() -> None:
    seed_master()
    preview = _preview(_cells(N21=1.5))
    name = "TC34/1 (65/35)"
    assert f"Ô N21: thuế (%) của sợi {name} phải từ 0 đến dưới 100." in preview.errors
    assert not preview.can_create
