"""Extension 2026-12-25: factors of a customer (4.7a, UC-111, BR-224, BR-225, AC-298..AC-304)."""

from datetime import date
from decimal import Decimal
from typing import Any

import pytest

from backend.core.base import EmptyRequest
from backend.core.exceptions import AppError, BusinessRuleViolation
from backend.features.woven_costing.business.costing_business import CostingBusiness
from backend.features.woven_costing.business.customer_factor_business import CustomerFactorBusiness
from backend.features.woven_costing.business.norm_lookup_business import NormLookupBusiness
from backend.features.woven_costing.business.translation_business import TranslationBusiness
from backend.features.woven_costing.business.weaving_business import WeavingBusiness
from backend.features.woven_costing.dto.costsheet_dto import CostsheetActionRequest
from backend.features.woven_costing.dto.customer_factor_dto import CustomerFactorLineDTO, SaveCustomerFactorsRequest
from backend.features.woven_costing.dto.master_dto import UpdateCustomerRequest
from backend.features.woven_costing.models.cost_items import CostItems
from backend.features.woven_costing.models.costing_context import CostingContext
from backend.features.woven_costing.models.costsheet import Costsheet
from backend.features.woven_costing.models.costsheet_input import WeavingInput
from backend.features.woven_costing.models.enums import CostItem, CustomerTeam, FactorStage, SaleForm
from backend.features.woven_costing.models.master import (
    Customer,
    CustomerFactorLine,
    CustomerFactorTable,
    FabricFactor,
    NamedCustomerFactors,
)
from backend.features.woven_costing.models.norm_set import initial_tables
from backend.features.woven_costing.models.parameter_set import ParameterValues
from backend.features.woven_costing.models.user_language import AppLanguage
from backend.features.woven_costing.repositories.costsheet_repository import CostsheetRepository
from backend.features.woven_costing.repositories.master_repository import CustomerFactorRepository, CustomerRepository
from backend.features.woven_costing.services.calculate_costsheet_service import CalculateCostsheetService
from backend.features.woven_costing.services.create_costsheet_service import CreateCostsheetService
from backend.features.woven_costing.services.list_customer_factors_service import ListCustomerFactorsService
from backend.features.woven_costing.services.save_customer_factors_service import SaveCustomerFactorsService
from backend.features.woven_costing.services.save_draft_service import SaveDraftService
from backend.features.woven_costing.services.submit_costsheet_service import SubmitCostsheetService
from backend.features.woven_costing.services.update_customer_service import UpdateCustomerService
from backend.features.woven_costing.tests.helpers import (
    LEAD_FS1,
    SALES_FS1,
    SO,
    TODAY,
    as_user,
    create_request,
    full_input,
    seed_master,
)
from backend.features.woven_costing.tests.test_ac09_real_costsheets import CASES_20261208, R3, _check

D = Decimal
S, C = FactorStage, CostItem
START = date(2026, 1, 1)
# stage, cost item, multiplier, addition, size materials, max ends (request of Sales 2026-12-25)
CAIMEI: tuple[tuple[Any, ...], ...] = (
    (S.WARPING, C.POWER, "20"),
    (S.WARPING, C.LABOR, "5"),
    (S.SIZING, C.POWER, "20"),
    (S.SIZING, C.LABOR, "5"),
    (S.SIZING, C.CHEMICAL, "1.5", "0", ["Cotton/OE", "PE", "VISCO"], 5000),
    (S.WEAVING, C.POWER, "1.1"),
    (S.WEAVING, C.LABOR, "2"),
    (S.CHECKING, C.POWER, "1.2"),
    (S.CHECKING, C.LABOR, "2"),
    (S.CHECKING, C.MATERIAL, "1", "250"),
)


def _line(stage: Any, item: Any, mul: str, add: str = "0", sizes: Any = (), ends: int | None = None) -> dict[str, Any]:
    return {"stage": stage, "cost_item": item, "multiplier": D(mul), "addition": D(add),
            "size_materials": list(sizes), "max_ends": ends}  # fmt: skip


def _table(*lines: tuple[Any, ...], **changes: Any) -> CustomerFactorTable:
    values = {"customer_id": "c1", "sale_forms": [SaleForm.WEAVING_JOB], "effective_from": START,
              "lines": [CustomerFactorLine(**_line(*x)) for x in (lines or CAIMEI)]}  # fmt: skip
    return CustomerFactorTable(**(values | changes))


def _named(*tables: CustomerFactorTable, name: str = "CAIMEI") -> list[NamedCustomerFactors]:
    return [NamedCustomerFactors(customer_name=name, table=t) for t in tables]


def _job(material: str = "PE", ends: str = "7000", **changes: Any) -> Costsheet:
    """R3 as Gia công dệt of Caimei, greige 100 cm wide: warp ends = warp density / 10 x 100."""
    specs = R3.fabric_snapshot.specs.model_copy(update={"greige_width_cm": D(100), "greige_warp_density": D(ends) / 10})
    snapshot = R3.fabric_snapshot.model_copy(update={"specs": specs})
    values = {"sale_form": SaleForm.WEAVING_JOB, "customer_name": "CAIMEI", "fabric_snapshot": snapshot,
              "weaving": WeavingInput(size_material=material, warping_band="Có")}  # fmt: skip
    return R3.model_copy(update=values | changes)


def _stages(sheet: Costsheet, table: CustomerFactorTable | None, factors: list[FabricFactor] | None = None) -> Any:
    context = CostingContext(costsheet=sheet, tables=initial_tables(), params=ParameterValues(),
                             factors=factors or [], customer_factors=table)  # fmt: skip
    outcome = WeavingBusiness(context).calculate(D(5000), D(0), D(1))
    return {s.stage: s.norm for s in outcome.stages}, outcome


def _plain(sheet: Costsheet) -> dict[str, CostItems]:
    """Norms of the tables before any factor."""
    w = WeavingBusiness(CostingContext(costsheet=sheet, tables=initial_tables(), params=ParameterValues()))
    lookup = NormLookupBusiness(initial_tables())
    ends = w.warp_ends()
    size = lookup.size_norm(sheet.weaving.size_material, w.size_band(sheet.weaving.size_material, ends))
    weave = lookup.weave_norm(24)
    warping, check = w.warping_norm(ends), w.check_norm()
    assert size and weave and warping and check
    return {"Mắc Hồ": size.items, "Dệt": weave.items, "Mắc phân băng": warping, "Kiểm": check}


def _total(items: CostItems, **mul: str) -> Decimal:
    values = items.as_dict()
    for field, factor in mul.items():
        values[field] *= D(factor)
    return sum(values.values(), D(0))


def test_ac299_every_factor_of_caimei() -> None:
    sheet = _job()
    plain = _plain(sheet)
    norms, outcome = _stages(sheet, _table())
    assert norms["Mắc phân băng"] == _total(plain["Mắc phân băng"], power="20", labor="5")
    assert norms["Mắc Hồ"] == _total(plain["Mắc Hồ"], chemical="1.11", power="20", labor="5")  # 7 000 ends: no x1.5
    assert norms["Dệt"] == _total(plain["Dệt"], power="1.1", labor="2")
    assert round(norms["Kiểm"], 12) == round(_total(plain["Kiểm"], power="1.2", labor="2") + 250, 12)
    used = outcome.customer_factors
    assert used.customer_name == "CAIMEI" and used.effective_from == START
    assert len(used.lines) == 9 and C.CHEMICAL not in {x.cost_item for x in used.lines}


@pytest.mark.parametrize(
    ("material", "ends", "chemical"),
    [("PE", "4999", "1.665"), ("cotton/oe", "4999", "1.665"), ("PE", "5000", "1.11"), ("TC", "4999", "1.11")],
)
def test_ac300_size_chemicals_only_with_the_conditions(material: str, ends: str, chemical: str) -> None:
    sheet = _job(material, ends)
    norms, _ = _stages(sheet, _table())
    assert norms["Mắc Hồ"] == _total(_plain(sheet)["Mắc Hồ"], chemical=chemical, power="20", labor="5")


def test_ac301_other_sale_form_or_customer() -> None:
    business = CustomerFactorBusiness()
    tables = _named(_table())
    assert business.table_for(_job(), tables) is tables[0].table
    assert business.table_for(_job(sale_form=SaleForm.GREIGE), tables) is None
    assert business.table_for(_job(customer_name="ICHI"), tables) is None
    assert business.table_for(_job(customer_name=""), _named(_table(), name="")) is None


def test_ac302_customer_first_then_fabric() -> None:
    sheet = _job()
    plain = _plain(sheet)

    def fabric(stage: FactorStage, item: CostItem, mul: str, add: str = "0") -> FabricFactor:
        return FabricFactor(tcfno=sheet.tcfno, stage=stage, cost_item=item, multiplier=D(mul), addition=D(add),
                            effective_from=START)  # fmt: skip

    norms, _ = _stages(sheet, _table(), [fabric(S.WEAVING, C.LABOR, "1.25"),
                                         fabric(S.WEAVING, C.MATERIAL, "1.12", "231")])  # fmt: skip
    assert norms["Dệt"] == _total(plain["Dệt"], power="1.1", labor="2", material="1.12") + 231
    # a customer line whose condition is not met leaves the fabric factor in force
    norms, _ = _stages(sheet, _table(), [fabric(S.SIZING, C.CHEMICAL, "3")])
    assert norms["Mắc Hồ"] == _total(plain["Mắc Hồ"], chemical="3.33", power="20", labor="5")


def test_ac303_dates_stopped_and_newest() -> None:
    day = _job().costing_date
    old, new = _table(), _table(effective_from=day)
    later = _table(effective_from=date(day.year + 1, 1, 1))
    stopped = _table(effective_from=day, active=False)

    def pick(*tables: CustomerFactorTable) -> Any:
        return CustomerFactorBusiness().table_for(_job(), _named(*tables, name="CaiMei"))

    assert pick(later) is None and pick(stopped) is None
    assert pick(old, new, later) is new and pick(old, stopped, later) is old


def test_ac304_without_a_table_nothing_moves() -> None:
    for name, sheet, gp, op in CASES_20261208:
        _check(name, sheet, gp, op)
    context = CostingContext(costsheet=_job(), tables=initial_tables(), params=ParameterValues())
    assert CostingBusiness().calculate(context).customer_factors is None


# ---- UC-111 and the whole app -----------------------------------------------------------------------------------------
def _caimei() -> Customer:
    seed_master()
    return CustomerRepository().add(Customer(customer_code="CAIM", name="CAIMEI", team=CustomerTeam.FS1))


def _request(customer_id: str, *lines: tuple[Any, ...], **changes: Any) -> SaveCustomerFactorsRequest:
    values = {"customer_id": customer_id, "sale_forms": [SaleForm.WEAVING_JOB], "effective_from": START,
              "lines": [CustomerFactorLineDTO(**_line(*x)) for x in (lines or CAIMEI)]}  # fmt: skip
    return SaveCustomerFactorsRequest(**(values | changes))


def _refused(request: SaveCustomerFactorsRequest) -> str:
    with as_user(SO), pytest.raises(BusinessRuleViolation) as error:
        SaveCustomerFactorsService().handle(request)
    return error.value.message


def test_ac298_save_list_edit_stop() -> None:
    customer = _caimei()
    with as_user(SO):
        message = SaveCustomerFactorsService().handle(_request(customer.id)).message
    assert message == "Đã lưu hệ số của khách CAIMEI."
    listed = ListCustomerFactorsService(today=TODAY).handle(EmptyRequest())
    row = listed.rows[0]
    assert (row.customer_name, len(row.lines), row.active) == ("CAIMEI", 10, True)
    assert row.lines[4].size_materials == ["Cotton/OE", "PE", "VISCO"] and row.lines[4].max_ends == 5000
    assert "PE" in listed.size_materials and "CAIMEI" in [c.name for c in listed.customers]
    taken = "Khách CAIMEI đã có bảng hệ số hiệu lực từ 01/01/2026."
    assert _refused(_request(customer.id)) == taken
    with as_user(SO):
        SaveCustomerFactorsService().handle(_request(customer.id, id=row.id, active=False))
        SaveCustomerFactorsService().handle(_request(customer.id, (S.WEAVING, C.LABOR, "3")))
    assert _refused(_request(customer.id, id=row.id)) == taken  # in use again on the same date
    assert sorted((len(t.lines), t.active) for t in CustomerFactorRepository().list_all()) == [(1, True), (10, False)]
    for user in (SALES_FS1, LEAD_FS1):
        with as_user(user), pytest.raises(AppError):
            SaveCustomerFactorsService().handle(_request(customer.id, effective_from=TODAY))


def test_ac298_messages() -> None:
    customer = _caimei()
    size = (S.SIZING, C.CHEMICAL, "1.5")
    assert _refused(_request("")) == "Vui lòng chọn khách hàng."
    assert _refused(_request(customer.id, sale_forms=[])) == "Vui lòng chọn ít nhất 1 hình thức bán."
    assert _refused(_request(customer.id, lines=[])) == "Vui lòng nhập ít nhất 1 dòng hệ số."
    assert _refused(_request(customer.id, size, size)) == "Dòng 2: trùng Mắc Hồ – Hóa chất."
    assert _refused(_request(customer.id, (S.WEAVING, C.LABOR, "0"))) == "Dòng 1: hệ số nhân phải lớn hơn 0."
    only_size = "Dòng 1: nguyên liệu hồ và tổng canh chỉ dùng cho Mắc Hồ."
    assert _refused(_request(customer.id, (S.WEAVING, C.LABOR, "2", "0", ["PE"]))) == only_size
    assert _refused(_request(customer.id, (S.WEAVING, C.LABOR, "2", "0", [], 5000))) == only_size
    unknown = 'Dòng 1: nguyên liệu hồ "LEN" không có trong bảng định mức.'
    assert _refused(_request(customer.id, (*size, "0", ["PE", "LEN"]))) == unknown
    assert CustomerFactorRepository().list_all() == []


def _weave(response: Any) -> Decimal:
    return next(s.norm for s in response.result.weaving_stages if s.stage == "Dệt")


def test_ac299_ac303_ac304_the_whole_way_and_a_renamed_customer() -> None:
    customer = _caimei()
    with as_user(SALES_FS1):
        sheet = CreateCostsheetService(today=TODAY).handle(
            create_request(customer_name="CAIMEI", sale_form=SaleForm.WEAVING_JOB)
        )
        before = CalculateCostsheetService(today=TODAY).handle(full_input(sheet))
    assert before.result.customer_factors is None
    with as_user(SO):
        SaveCustomerFactorsService().handle(_request(customer.id))
    with as_user(SALES_FS1):
        saved = SaveDraftService(today=TODAY).handle(full_input(sheet))
    assert saved.result.customer_factors is not None and saved.result.customer_factors.customer_name == "CAIMEI"
    assert _weave(saved) > _weave(before) and saved.result.cogs_vnd > before.result.cogs_vnd
    with as_user(SO):
        UpdateCustomerService().handle(
            UpdateCustomerRequest(id=customer.id, name="CAIMEI VN", customer_code="CAIM", team=CustomerTeam.FS1)
        )
    stored = CostsheetRepository().get(sheet.id)
    assert stored is not None and stored.customer_name == "CAIMEI VN"
    renamed = full_input(sheet, customer_name="CAIMEI VN")
    with as_user(SALES_FS1):
        assert _weave(CalculateCostsheetService(today=TODAY).handle(renamed)) == _weave(saved)
        SaveDraftService(today=TODAY).handle(renamed)
        SubmitCostsheetService(today=TODAY).handle(CostsheetActionRequest(costsheet_id=sheet.id))
    # AC-304: a document no longer editable keeps the factors it was calculated with
    table = CustomerFactorRepository().list_all()[0]
    CustomerFactorRepository().update(table.model_copy(update={"active": False}))
    with as_user(LEAD_FS1):
        kept = CalculateCostsheetService(today=TODAY).handle(renamed)
    assert _weave(kept) == _weave(saved) and kept.result.customer_factors is not None


def test_ac304_costsheets_stored_before_open_as_before() -> None:
    data = R3.model_dump()
    data["result"].pop("customer_factors")
    assert Costsheet.model_validate(data).result.customer_factors is None


def test_new_texts_have_an_english_version() -> None:
    english = TranslationBusiness(AppLanguage.EN)
    assert english.text("Đã lưu hệ số của khách CAIMEI.") == "Factors of customer CAIMEI saved."
    assert english.text("Khách CAIMEI đã có bảng hệ số hiệu lực từ 01/01/2026.") == (
        "Customer CAIMEI already has a factor table effective from 01/01/2026."
    )
    assert english.text("Hệ số theo khách hàng") == "Factors by customer"
