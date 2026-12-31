"""Fix 2026-12-31 (BR-06, AC-349): yarns bought already twisted and a twist of zero are not suggested as Se."""

import pytest

from backend.features.woven_costing.business.hint_business import HintBusiness
from backend.features.woven_costing.models.enums import SaleForm, YarnDirection
from backend.features.woven_costing.models.fabric import FabricYarn
from backend.features.woven_costing.repositories.fabric_repository import FabricRepository
from backend.features.woven_costing.services.create_costsheet_service import CreateCostsheetService
from backend.features.woven_costing.services.save_draft_service import SaveDraftService
from backend.features.woven_costing.tests.helpers import (
    FABRIC,
    SALES_FS1,
    TODAY,
    as_user,
    create_request,
    full_input,
    seed_master,
)

READY = "ARAMID 10/2 (50Cn/50Kr) se sẳn"


@pytest.mark.parametrize(
    ("raw", "name", "tpm", "suggested"),
    [
        (READY, READY, "0.0000T/M", False),
        ("ARAMID 20/2 SE SAN", "ARAMID 20/2 SE SAN", "350.0000T/M", False),
        ("ACRYLIC 40/1 SE SẴN", "ACRYLIC 40/1 SE SẴN", "350T/M", False),
        ("ARAMID 20/1", "ARAMID 20/2 SE SAN", "350.0000T/M", True),  # the yarn on the costsheet is the single one
        ("TC 30/2 (65/35) YD", "TC 30/2 (65/35) YD", "0.0000T/M", False),
        ("DTY 75D/36F/1", "DTY 75D/36F/1", "400T/M", True),
        ("DTY 75D/36F/1", "DTY 75D/36F/1", "0.5T/M", True),
        ("DTY 75D/36F/1", "DTY 75D/36F/1", "", False),
    ],
)
def test_ac349_suggestion(raw: str, name: str, tpm: str, suggested: bool) -> None:
    yarn = FabricYarn(direction=YarnDirection.WARP, seq=1, yarn_name=name, raw_yarn_name=raw, twist_tpm=tpm)
    assert HintBusiness().twist_suggested(yarn) is suggested


def test_ac349_no_se_and_no_cone_line_but_sales_may_tick() -> None:
    seed_master()
    fabric = FabricRepository().by_tcfno(FABRIC)
    assert fabric is not None
    ready = {"yarn_name": READY, "raw_yarn_name": READY, "twist_tpm": "0.0000T/M"}
    yarns = [y.model_copy(update=ready) for y in fabric.yarns if y.seq == 1]
    rates = {YarnDirection.WARP: 60, YarnDirection.WEFT: 40}
    yarns = [y.model_copy(update={"rate": rates[y.direction]}) for y in yarns]
    FabricRepository().update(fabric.model_copy(update={"yarns": yarns}))
    with as_user(SALES_FS1):
        sheet = CreateCostsheetService(today=TODAY).handle(create_request(sale_form=SaleForm.WEAVING_JOB))
        assert not any(y.is_twisted for y in sheet.yarn_lines)
        assert sheet.input.twist_lines == [] and sheet.input.weaving.cone_lines == []
        typed = full_input(sheet)
        lines = [y.model_copy(update={"is_twisted": True}) for y in typed.yarn_lines]
        saved = SaveDraftService(today=TODAY).handle(typed.model_copy(update={"yarn_lines": lines}))
    assert all(y.is_twisted for y in saved.yarn_lines)
