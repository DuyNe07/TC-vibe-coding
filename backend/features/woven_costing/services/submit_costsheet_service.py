"""UC-20 Gửi duyệt (saves the typed cells first when they are sent, then checks and sends)."""

from datetime import date
from typing import Any

from backend.core.base import BaseService, ensure_unchanged, stamp_of, utc_now
from backend.features.woven_costing.builders.costsheet_input_builder import CostsheetInputBuilder
from backend.features.woven_costing.builders.costsheet_response_builder import CostsheetResponseBuilder
from backend.features.woven_costing.business.access_business import AccessBusiness
from backend.features.woven_costing.business.approval_business import ApprovalBusiness
from backend.features.woven_costing.business.costsheet_business import CostsheetBusiness
from backend.features.woven_costing.business.email_business import EmailBusiness
from backend.features.woven_costing.business.fabric_business import FabricBusiness
from backend.features.woven_costing.business.hint_business import HintBusiness
from backend.features.woven_costing.business.quote_pick_business import QuotePickBusiness
from backend.features.woven_costing.business.quote_request_business import QuoteRequestBusiness
from backend.features.woven_costing.business.submission_business import SubmissionBusiness
from backend.features.woven_costing.business.workflow_business import WorkflowBusiness
from backend.features.woven_costing.dto.costsheet_dto import CostsheetActionRequest, CostsheetResponse
from backend.features.woven_costing.exceptions import CostsheetNotFoundError, CostsheetValidationError
from backend.features.woven_costing.models.access import SO_TEAM
from backend.features.woven_costing.models.costsheet import CostsheetHistory
from backend.features.woven_costing.models.enums import CostsheetStatus, DyePlant, HistoryAction
from backend.features.woven_costing.models.parameter_set import ParameterValues
from backend.features.woven_costing.repositories.costing_data import load_costing_data, load_costsheet_view
from backend.features.woven_costing.repositories.costsheet_repository import (
    CostsheetHistoryRepository,
    CostsheetRepository,
)
from backend.features.woven_costing.repositories.email_data import notify, outcome_texts
from backend.features.woven_costing.repositories.master_repository import CustomerRepository
from backend.features.woven_costing.repositories.norm_repository import ParameterSetRepository
from backend.features.woven_costing.repositories.quote_repository import QuoteRequestRepository


class SubmitCostsheetService(BaseService[CostsheetActionRequest, CostsheetResponse]):
    exclusive = (CostsheetRepository,)

    def __init__(
        self, repository: CostsheetRepository | None = None, today: date | None = None, mailer: Any = None
    ) -> None:
        self.repository = repository or CostsheetRepository()
        self.today = today or date.today()
        self._mailer = mailer

    def execute(self, request: CostsheetActionRequest) -> CostsheetResponse:
        access = AccessBusiness()
        user = self.current_user
        access.ensure_use_case(user, "UC-20")
        sheet = self.repository.get(request.costsheet_id)
        if sheet is None:
            raise CostsheetNotFoundError("Không tìm thấy costsheet.")
        ensure_unchanged(request.data_stamp, [sheet])
        access.ensure_owner(user, sheet)
        workflow = WorkflowBusiness()
        workflow.ensure_editable(sheet)
        business = CostsheetBusiness()
        typed = request.input
        code = FabricBusiness().ensure_code(typed.tcfno if typed and typed.tcfno else sheet.tcfno)
        data = load_costing_data(code)
        wanted = None
        if typed is not None:
            if code != sheet.tcfno and data.fabric is not None:
                snapshot = FabricBusiness().snapshot(data.fabric)
                sheet = sheet.model_copy(update={"fabric_snapshot": snapshot, "fabric_overridden": False, "tcfno": code,
                                                 "yarn_lines": HintBusiness().build_yarn_lines(snapshot)})  # fmt: skip
                typed = typed.model_copy(update={"yarn_lines": []})
            sheet = CostsheetInputBuilder(sheet, typed, self.today, typed.confirm_yarn_prices).build()
            oc_no = workflow.clean_oc(typed.oc_no) if typed.oc_no.strip() else ""
            if oc_no:
                workflow.ensure_oc(oc_no)
                workflow.ensure_oc_one_costsheet(oc_no, sheet.costsheet_no, self.repository.latest_versions())  # BR-169
            sheet = sheet.model_copy(update={"oc_no": oc_no})
            wanted = {o.code: o.used_value for o in typed.parameter_overrides}
        business.check_header(sheet, [c.name for c in CustomerRepository().list_all()], data.fabric is not None)
        sheet = business.recalculate(sheet, data, self.today, wanted)
        params = ParameterSetRepository().effective_on(sheet.costing_date)
        valid_days = int((params.values if params else ParameterValues()).yarn_price_valid_days)
        holidays = {h.date for h in data.holidays}
        errors = SubmissionBusiness().submit_errors(sheet, self.today, holidays, valid_days)
        if sheet.dye_plant == DyePlant.TCDN:  # 2026-12-03 phase 2: BR-142 / BR-143 reasons, BR-144 open requests
            errors += QuotePickBusiness().reason_errors(sheet.tcdn_dyeing)
            errors += QuoteRequestBusiness().open_errors(QuoteRequestRepository().of_document(sheet.id), sheet.id)
        if errors:
            self.repository.update(sheet)
            self.logger.info("UC-20 %s blocked: %s", sheet.label, errors)
            refused = CostsheetValidationError("Chưa gửi duyệt được:\n" + "\n".join(errors), details=errors)
            refused.data_stamp = stamp_of([sheet])
            raise refused
        versions = self.repository.versions(sheet.costsheet_no)
        auto = workflow.auto_approves(sheet, versions)
        history = CostsheetHistoryRepository()
        who, name = access.username(user), access.display_name(user)
        if auto:
            workflow.ensure_transition(sheet.model_copy(update={"status": CostsheetStatus.CHO_DUYET}),
                                       CostsheetStatus.DA_DUYET)  # fmt: skip
            sheet = sheet.model_copy(update={"status": CostsheetStatus.DA_DUYET, "approved_by": who,
                                             "approved_by_name": f"{name} (duyệt tự động)",
                                             "approved_at": utc_now()})  # fmt: skip
            sheet, closing = ApprovalBusiness().close_on_approval(sheet, self.repository.list_all(), who, name)
            self.repository.save_many([sheet, *business.superseded(sheet, versions)])
            history.add(CostsheetHistory(costsheet_no=sheet.costsheet_no, version=sheet.version,
                                         action=HistoryAction.AUTO_APPROVE, by=who, by_name=name))  # fmt: skip
            if closing is not None:  # BR-170 b (2026-12-09)
                history.add(closing)
            message = f"Phiên bản {sheet.version} không thay đổi giá so với phiên bản đã duyệt nên được duyệt tự động."
            if closing is not None:
                message += f" Phiếu đã chốt đơn với OC {sheet.oc_no}."
        else:
            workflow.ensure_transition(sheet, CostsheetStatus.CHO_DUYET)
            sheet = self.repository.update(sheet.model_copy(update={"status": CostsheetStatus.CHO_DUYET}))
            history.add(CostsheetHistory(costsheet_no=sheet.costsheet_no, version=sheet.version,
                                         action=HistoryAction.SUBMIT, by=who, by_name=name))  # fmt: skip
            team_name = "Dệt" if sheet.team == "DET" else sheet.team  # BR-188
            approver = "Phòng SO" if sheet.team == SO_TEAM else f"trưởng team {team_name}"  # BR-53
            message = (
                f"Đã gửi duyệt costsheet {sheet.costsheet_no} v{sheet.version}. "
                f"Người duyệt: {approver} hoặc trưởng đơn vị."
            )
        self.logger.info("UC-20 %s -> %s (auto=%s)", sheet.label, sheet.status, auto)
        note = warning = ""
        if not auto:  # BR-148 E-01 (no e-mail when approved automatically)
            emails = EmailBusiness()
            team = sheet.team
            self.end_exclusive()  # everything is stored: a slow mail server keeps nobody waiting
            outcome = notify(
                self._mailer or self.mailer,
                emails.resolve,
                emails.costsheet_waiting(sheet),  # BR-205
                lambda book: emails.waiting_recipients(emails.approvers(book, team), book, who),
                who,
                name,
                keep_actor=True,
            )  # BR-191: the submitter only when he asked for a copy
            note, warning = outcome_texts([outcome])
        view = load_costsheet_view(sheet)
        response = CostsheetResponseBuilder(
            sheet,
            view,
            actions=business.allowed_actions(sheet, user, view.versions, view.fabric_source),
            editable=business.is_editable(sheet, user),
            message=message,
            auto_approved=auto,
        ).build()
        return response.model_copy(update={"email_note": note, "email_warning": warning})
