"""UC-114 step 2: đổi nguồn thông số vải của phiếu, tính lại, lưu và ghi lịch sử (BR-232)."""

from datetime import date

from backend.core.base import BaseService, ensure_unchanged
from backend.features.woven_costing.builders.costsheet_input_builder import CostsheetInputBuilder
from backend.features.woven_costing.builders.costsheet_response_builder import CostsheetResponseBuilder
from backend.features.woven_costing.business.access_business import AccessBusiness
from backend.features.woven_costing.business.costsheet_business import CostsheetBusiness
from backend.features.woven_costing.business.fabric_business import FabricBusiness
from backend.features.woven_costing.business.fabric_source_business import FabricSourceBusiness
from backend.features.woven_costing.business.numbers import vnd_text
from backend.features.woven_costing.business.workflow_business import WorkflowBusiness
from backend.features.woven_costing.dto.costsheet_dto import ChangeFabricSourceRequest, CostsheetResponse
from backend.features.woven_costing.exceptions import CostsheetNotFoundError
from backend.features.woven_costing.models.costsheet import CostsheetHistory
from backend.features.woven_costing.models.enums import CostsheetStatus, HistoryAction
from backend.features.woven_costing.repositories.costing_data import load_costing_data, load_costsheet_view
from backend.features.woven_costing.repositories.costsheet_repository import (
    CostsheetHistoryRepository,
    CostsheetRepository,
)
from backend.features.woven_costing.repositories.master_repository import CustomerRepository

INCOMPLETE = " (chưa đủ giá sợi)"


class ChangeFabricSourceService(BaseService[ChangeFabricSourceRequest, CostsheetResponse]):
    exclusive = (CostsheetRepository,)

    def __init__(self, repository: CostsheetRepository | None = None, today: date | None = None) -> None:
        self.repository = repository or CostsheetRepository()
        self.today = today or date.today()

    def execute(self, request: ChangeFabricSourceRequest) -> CostsheetResponse:
        access = AccessBusiness()
        user = self.current_user
        access.ensure_use_case(user, "UC-114")
        sheet = self.repository.get(request.costsheet_id)
        if sheet is None:
            raise CostsheetNotFoundError("Không tìm thấy costsheet.")
        ensure_unchanged(request.data_stamp, [sheet])
        access.ensure_owner(user, sheet)
        business, sources = CostsheetBusiness(), FabricSourceBusiness()
        sources.ensure_status(sheet.is_editable_status)
        typed = request.input
        code = FabricBusiness().ensure_code(typed.tcfno if typed and typed.tcfno else sheet.tcfno)
        data = load_costing_data(code)
        wanted = None
        if typed is not None:  # the cells typed and not saved yet count
            if data.fabrics is not None and code != sheet.tcfno:
                sheet = business.use_fabric(sheet, data.fabrics, typed.sale_form, standard=data.standard(typed.sale_form))
                typed = typed.model_copy(update={"yarn_lines": []})
            sheet = CostsheetInputBuilder(sheet, typed, self.today, typed.confirm_yarn_prices).build()
            wanted = {o.code: o.used_value for o in typed.parameter_overrides}
        sources.ensure_can_change(data.fabrics, request.source, code)
        business.check_header(sheet, [c.name for c in CustomerRepository().list_all()], data.fabric is not None)
        workflow = WorkflowBusiness()
        if typed is not None:
            oc_no = workflow.clean_oc(typed.oc_no) if typed.oc_no.strip() else ""
            if oc_no:
                workflow.ensure_oc(oc_no)
                workflow.ensure_oc_one_costsheet(oc_no, sheet.costsheet_no, self.repository.latest_versions())
            sheet = sheet.model_copy(update={"oc_no": oc_no})
        before = business.recalculate(sheet, data, self.today, wanted)
        after = business.change_source(before, data, request.source, self.today)
        if after.status == CostsheetStatus.TRA_LAI:  # saved like UC-17
            workflow.ensure_transition(after, CostsheetStatus.NHAP)
            after = after.model_copy(update={"status": CostsheetStatus.NHAP})
        after = self.repository.update(after)
        costs = [
            vnd_text(s.result.unit_cost_vnd) + (INCOMPLETE if sources.unpriced(s.yarn_lines, s.sale_form) else "")
            for s in (before, after)
        ]
        prices = f"Giá vốn {costs[0]} -> {costs[1]} đ/m"
        CostsheetHistoryRepository().add(
            CostsheetHistory(
                costsheet_no=after.costsheet_no,
                version=after.version,
                action=HistoryAction.SAVE,
                by=access.username(user),
                by_name=access.display_name(user),
                comment=f"Đổi nguồn mã vải: {before.fabric_source} -> {after.fabric_source}. {prices}",
            )
        )
        self.logger.info("UC-114 %s: %s -> %s", after.label, before.fabric_source, after.fabric_source)
        view = load_costsheet_view(after)
        return CostsheetResponseBuilder(
            after,
            view,
            actions=business.allowed_actions(after, user, view.versions, view.fabric_source),
            editable=business.is_editable(after, user),
            message=f"Đã đổi nguồn mã vải {after.tcfno} sang {after.fabric_source}. {prices}.",
        ).build()
