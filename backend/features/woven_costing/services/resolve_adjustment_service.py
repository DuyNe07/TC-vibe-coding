"""UC-119 Xử lý một mục cần điều chỉnh trên phiếu nháp (BR-243): lưu các ô đang gõ, tính lại và lưu."""

from datetime import date

from backend.core.base import BaseService, ensure_unchanged
from backend.features.woven_costing.builders.costsheet_input_builder import CostsheetInputBuilder
from backend.features.woven_costing.builders.costsheet_response_builder import CostsheetResponseBuilder
from backend.features.woven_costing.business.access_business import AccessBusiness
from backend.features.woven_costing.business.adjustment_business import AdjustmentBusiness
from backend.features.woven_costing.business.costsheet_business import CostsheetBusiness
from backend.features.woven_costing.business.workflow_business import WorkflowBusiness
from backend.features.woven_costing.dto.costsheet_dto import CostsheetResponse
from backend.features.woven_costing.dto.standard_dto import ResolveAdjustmentRequest
from backend.features.woven_costing.exceptions import CostsheetNotFoundError, WovenCostingError
from backend.features.woven_costing.models.costsheet import CostsheetHistory
from backend.features.woven_costing.models.enums import CostsheetStatus, HistoryAction
from backend.features.woven_costing.repositories.costing_data import load_costing_data, load_costsheet_view
from backend.features.woven_costing.repositories.costsheet_repository import (
    CostsheetHistoryRepository,
    CostsheetRepository,
)


class ResolveAdjustmentService(BaseService[ResolveAdjustmentRequest, CostsheetResponse]):
    exclusive = (CostsheetRepository,)

    def __init__(self, repository: CostsheetRepository | None = None, today: date | None = None) -> None:
        self.repository = repository or CostsheetRepository()
        self.today = today or date.today()

    def execute(self, request: ResolveAdjustmentRequest) -> CostsheetResponse:
        access, business, workflow = AccessBusiness(), CostsheetBusiness(), WorkflowBusiness()
        user = self.current_user
        access.ensure_use_case(user, "UC-119")
        sheet = self.repository.get(request.costsheet_id)
        if sheet is None:
            raise CostsheetNotFoundError("Không tìm thấy costsheet.")
        ensure_unchanged(request.data_stamp, [sheet])
        access.ensure_owner(user, sheet)
        workflow.ensure_editable(sheet)
        typed, wanted = request.input, None
        if typed is not None:  # the cells typed and not saved yet are kept
            if typed.tcfno and typed.tcfno.strip().upper() != sheet.tcfno:
                raise WovenCostingError('Bạn đang đổi mã vải. Hãy bấm "Lưu nháp" trước rồi xử lý mục này.')
            oc_no = sheet.oc_no
            sheet = CostsheetInputBuilder(sheet, typed, self.today, typed.confirm_yarn_prices).build()
            sheet = sheet.model_copy(update={"oc_no": oc_no})  # the OC is saved by "Lưu nháp" / "Lưu OC"
            business.check_yarn_tax(sheet)
            wanted = {o.code: o.used_value for o in typed.parameter_overrides}
        who, name = access.username(user), access.display_name(user)
        item = next((i for i in sheet.adjustments if i.id == request.item_id), None)
        sheet = AdjustmentBusiness().apply(sheet, request.item_id, request.action, request.line_seq, name)
        sheet = business.recalculate(sheet, load_costing_data(sheet.tcfno), self.today, wanted)
        if sheet.status == CostsheetStatus.TRA_LAI:  # saved like UC-17
            workflow.ensure_transition(sheet, CostsheetStatus.NHAP)
            sheet = sheet.model_copy(update={"status": CostsheetStatus.NHAP})
        sheet = self.repository.update(sheet)
        done = next((i for i in sheet.adjustments if i.id == request.item_id), None)
        label = f"{item.kind}: {item.in_file or item.yarn_name}" if item else ""
        CostsheetHistoryRepository().add(
            CostsheetHistory(costsheet_no=sheet.costsheet_no, version=sheet.version, action=HistoryAction.SAVE, by=who,
                             by_name=name, comment=f"Cần điều chỉnh - {label} -> {done.action if done else ''}")
        )  # fmt: skip
        left = len(sheet.to_adjust)
        self.logger.info("UC-119 %s: %s, %s items left", sheet.label, request.action, left)
        view = load_costsheet_view(sheet)
        return CostsheetResponseBuilder(
            sheet,
            view,
            actions=business.allowed_actions(sheet, user, view.versions, view.fabric_source),
            editable=business.is_editable(sheet, user),
            message=f"Còn {left} mục cần điều chỉnh." if left else "Đã xử lý hết các mục cần điều chỉnh.",
        ).build()
