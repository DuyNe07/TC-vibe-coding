"""Fix 2026-12-31 (BR-242, AC-350): on a draft made from a file, a yarn without price waits for a price in VND."""

from backend.features.woven_costing.models.enums import Currency, YarnDirection
from backend.features.woven_costing.repositories.fabric_repository import FabricRepository
from backend.features.woven_costing.services.create_costsheet_service import CreateCostsheetService
from backend.features.woven_costing.services.save_draft_service import SaveDraftService
from backend.features.woven_costing.tests.helpers import (
    SALES_FS1,
    TODAY,
    as_user,
    create_request,
    full_input,
    make_fabric,
    seed_master,
)
from backend.features.woven_costing.tests.test_adjust_draft_20261230 import NEW_CODE, _make, _req


def _weft(sheet: object) -> object:
    return next(y for y in sheet.yarn_lines if y.direction == YarnDirection.WEFT)  # type: ignore[attr-defined]


def _save(sheet, currency=None):  # type: ignore[no-untyped-def]
    typed = full_input(sheet)
    lines = [y.model_copy(update={"price_input": s.price_input, "price_currency": s.price_currency})
             for y, s in zip(typed.yarn_lines, sheet.yarn_lines, strict=True)]  # fmt: skip
    if currency is not None:
        lines = [y if y.price_input else y.model_copy(update={"price_currency": currency}) for y in lines]
    with as_user(SALES_FS1):
        return SaveDraftService(today=TODAY).handle(typed.model_copy(update={"yarn_lines": lines}))


def test_ac350_unmatched_yarn_waits_in_vnd_and_the_choice_of_sales_stays() -> None:
    seed_master()
    sheet = _make(_req(D30="COTTON 20/1"))
    assert _weft(sheet).price_input is None and {y.price_currency for y in sheet.yarn_lines} == {Currency.VND}
    changed = _save(sheet, Currency.USD)
    assert _weft(changed).price_currency == Currency.USD
    assert _weft(_save(changed)).price_currency == Currency.USD  # calculated again: not put back


def test_ac350_code_entered_later_with_other_yarn_names() -> None:
    seed_master()
    sheet = _make(_req(D9=NEW_CODE, D30="COTTON 20/1", I9=163, I10=110, I11=91, I12=418))
    assert _weft(sheet).yarn_name == "COTTON 20/1"
    FabricRepository().add(make_fabric(NEW_CODE))
    after = _save(sheet)
    assert _weft(after).yarn_name == "DTY 150D/48F/1 SIM"
    assert _weft(after).price_input is None and _weft(after).price_currency == Currency.VND


def test_ac350_a_costsheet_typed_by_hand_still_starts_in_usd() -> None:
    seed_master()
    with as_user(SALES_FS1):
        sheet = CreateCostsheetService(today=TODAY).handle(create_request())
    assert {y.price_currency for y in sheet.yarn_lines} == {Currency.USD}
