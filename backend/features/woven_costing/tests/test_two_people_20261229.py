"""Fix 2026-12-29: two people work on one document; the screen sends back the version it shows (``data_stamp``)."""

from decimal import Decimal

import pytest

from backend.core.base import EmptyRequest
from backend.core.exceptions import AppError, StaleDataError
from backend.features.woven_costing.dto.costsheet_dto import CostsheetActionRequest, GetCostsheetRequest
from backend.features.woven_costing.dto.dyeing_job_dto import CreateDyeingJobRequest, DyeingJobActionRequest
from backend.features.woven_costing.dto.master_dto import ListCustomersRequest, UpdateCustomerRequest
from backend.features.woven_costing.services.approve_costsheet_service import ApproveCostsheetService
from backend.features.woven_costing.services.calculate_costsheet_service import CalculateCostsheetService
from backend.features.woven_costing.services.create_costsheet_service import CreateCostsheetService
from backend.features.woven_costing.services.create_dyeing_job_service import CreateDyeingJobService
from backend.features.woven_costing.services.get_costsheet_service import GetCostsheetService
from backend.features.woven_costing.services.list_customers_service import ListCustomersService
from backend.features.woven_costing.services.list_fabric_factors_service import ListFabricFactorsService
from backend.features.woven_costing.services.recall_costsheet_service import RecallCostsheetService
from backend.features.woven_costing.services.save_draft_service import SaveDraftService
from backend.features.woven_costing.services.submit_costsheet_service import SubmitCostsheetService
from backend.features.woven_costing.services.submit_dyeing_job_service import SubmitDyeingJobService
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


def _typed(sheet, **changes):  # type: ignore[no-untyped-def]
    return full_input(sheet, **changes).model_copy(update={"data_stamp": sheet.data_stamp})


def test_a_costsheet_saved_elsewhere_is_not_overwritten() -> None:
    seed_master()
    with as_user(SALES_FS1):
        opened = CreateCostsheetService(today=TODAY).handle(create_request())
        saved = SaveDraftService(today=TODAY).handle(_typed(opened, note="tab 1"))
        assert saved.data_stamp != opened.data_stamp
        late = CalculateCostsheetService(today=TODAY).handle(_typed(opened, note="tab 2"))
        assert late.data_stamp == opened.data_stamp  # recalculating does not make an old screen new
        with pytest.raises(StaleDataError):
            SaveDraftService(today=TODAY).handle(_typed(late, note="tab 2"))
        assert GetCostsheetService().handle(GetCostsheetRequest(costsheet_id=opened.id)).input.note == "tab 1"
        assert SaveDraftService(today=TODAY).handle(_typed(saved, note="tab 1 again")).input.note == "tab 1 again"


def test_the_approver_approves_only_what_is_on_screen() -> None:
    seed_master()
    submit = SubmitCostsheetService(today=TODAY)
    with as_user(SALES_FS1):
        opened = CreateCostsheetService(today=TODAY).handle(create_request())
        draft = SaveDraftService(today=TODAY).handle(_typed(opened))
        seen = submit.handle(CostsheetActionRequest(costsheet_id=opened.id, data_stamp=draft.data_stamp))
        again = RecallCostsheetService().handle(CostsheetActionRequest(costsheet_id=opened.id, reason="sửa giá"))
        cheaper = _typed(again, sell=Decimal("4.1"))
        sent = submit.handle(CostsheetActionRequest(costsheet_id=opened.id, data_stamp=again.data_stamp, input=cheaper))
    with as_user(LEAD_FS1):
        old = CostsheetActionRequest(costsheet_id=opened.id, data_stamp=seen.data_stamp, gp_warned=True)
        with pytest.raises(StaleDataError):
            ApproveCostsheetService().handle(old)
        assert sent.data_stamp != seen.data_stamp


def test_typed_cells_saved_by_a_refused_submit_can_be_saved_again() -> None:
    """BR-42 / BR-98: the cells are stored although the submit is refused: that is no change of somebody else."""
    seed_master()
    with as_user(SALES_FS1):
        opened = CreateCostsheetService(today=TODAY).handle(create_request())
        with pytest.raises(AppError) as refused:
            SubmitCostsheetService(today=TODAY).handle(
                CostsheetActionRequest(costsheet_id=opened.id, data_stamp=opened.data_stamp)
            )
        assert refused.value.data_stamp not in ("", opened.data_stamp)
        typed = full_input(opened).model_copy(update={"data_stamp": refused.value.data_stamp})
        SaveDraftService(today=TODAY).handle(typed)

        job = CreateDyeingJobService(today=TODAY).handle(CreateDyeingJobRequest(customer_name="Ichimura Sangyo"))
        with pytest.raises(AppError) as refused:
            SubmitDyeingJobService().handle(DyeingJobActionRequest(job_id=job.id, data_stamp=job.data_stamp))
        assert not isinstance(refused.value, StaleDataError)


def test_a_customer_changed_meanwhile_is_not_overwritten() -> None:
    seed_master()
    with as_user(SO):
        seen = ListCustomersService().handle(ListCustomersRequest()).rows[0]
        form = {"id": seen.id, "customer_code": seen.customer_code, "team": seen.team, "data_stamp": seen.data_stamp}
        UpdateCustomerService().handle(UpdateCustomerRequest(name="Ichimura A", **form))
        with pytest.raises(StaleDataError):
            UpdateCustomerService().handle(UpdateCustomerRequest(name="Ichimura B", **form))
        assert ListCustomersService().handle(ListCustomersRequest()).rows[0].name == "Ichimura A"
        assert all(row.data_stamp for row in ListFabricFactorsService().handle(EmptyRequest()).rows)
