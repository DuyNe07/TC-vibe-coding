"""2026-11-27 approving from "Việc chờ tôi": BR-101 Cần chú ý, BR-102 approving many, BR-103 previous approved version.
The approval of ONE costsheet / job order (UC-21 / UC-43) is also built here so that both ways stay the same."""

from collections.abc import Sequence
from decimal import Decimal

from backend.core.base import BaseBusiness, BaseBusinessRule, utc_now
from backend.features.woven_costing.models.approval import GP_REASON_MAX, GpCheck, GpConfirmation
from backend.features.woven_costing.models.costsheet import Costsheet, CostsheetHistory
from backend.features.woven_costing.models.dyeing_job import DyeingJob
from backend.features.woven_costing.models.enums import CostsheetStatus, DyePlant, HistoryAction, ShrinkageException

S = CostsheetStatus
SEP = " · "
PREVIOUS_STATUSES = (S.DA_DUYET, S.DA_CHOT_DON, S.DA_THAY_THE)  # BR-103


def pct_text(rate: Decimal) -> str:
    """0.125 -> "12,5%" (Vietnamese decimal comma, no useless zeros)."""
    text = f"{rate * 100:.2f}".rstrip("0").rstrip(".")
    return f"{text.replace('.', ',')}%"


def failed_text(label: str, reason: str) -> str:
    """BR-102 message of one costsheet / job order that could not be approved."""
    return f"Không duyệt được {label}: {reason}"


def low_gp_text(check: GpCheck) -> str:
    return f"GP% ({pct_text(check.gp_pct)}) thấp hơn ngưỡng {pct_text(check.threshold)}, cần xác nhận duyệt."


class GpConfirmedRule(BaseBusinessRule[GpCheck]):
    """BR-220: GP% below the threshold is approved only by somebody who saw the warning window."""

    code = "BR-220"
    message = "GP% thấp hơn ngưỡng, cần xác nhận duyệt."

    def is_satisfied_by(self, target: GpCheck) -> bool:
        return not target.below or target.warned is not False

    def describe_violation(self, target: GpCheck) -> str:
        return low_gp_text(target)


class ApprovalBusiness(BaseBusiness[Costsheet]):
    # ---- BR-101 --------------------------------------------------------------------------------------------------
    def attention(self, sheet: Costsheet) -> str:
        """BR-101 costsheet: the short "Cần chú ý" text (empty when nothing needs a look)."""
        r = sheet.result
        items: list[str] = []
        if r.gp_below:
            items.append(f"GP dưới ngưỡng {pct_text(r.gp_threshold)}")
        if r.op_below:
            items.append(f"OP dưới ngưỡng {pct_text(r.op_threshold)}")
        if r.low_shrinkage or sheet.shrinkage_exception != ShrinkageException.NONE:
            items.append(f"Độ co {pct_text(r.shrinkage)}")
        if sheet.parameter_overrides:
            items.append(f"Sửa {len(sheet.parameter_overrides)} tham số")
        if sheet.fabric_overridden:
            items.append("Sửa thông số vải")
        dyeing = sheet.tcdn_dyeing if sheet.dye_plant == DyePlant.TCDN else sheet.hcm_dyeing
        if dyeing.extra_cost is not None:
            items.append("Sửa chi phí phát sinh")
        return SEP.join(items)

    def job_attention(self, job: DyeingJob) -> str:
        """BR-101 dyeing job order: %GP of the order, lines under the threshold, lines with their own quote."""
        r = job.result
        items: list[str] = []
        if r.calculated and r.gp_below:
            items.append(f"%GP phiếu dưới ngưỡng {pct_text(r.gp_threshold)}")
        low = sum(1 for line in r.lines if line.gp_below)
        if low:
            items.append(f"{low} dòng %GP dưới ngưỡng")
        quoted = sum(1 for line in r.lines if line.quoted)
        if quoted:
            items.append(f"{quoted} dòng báo giá riêng")
        return SEP.join(items)

    # ---- BR-103 --------------------------------------------------------------------------------------------------
    def previous_approved(self, sheet: Costsheet, versions: Sequence[Costsheet]) -> Costsheet | None:
        """BR-103: the latest earlier version that was approved (Đã duyệt, Đã chốt đơn, Đã thay thế); None for v1."""
        earlier = [v for v in versions if v.version < sheet.version and v.status in PREVIOUS_STATUSES]
        return max(earlier, key=lambda v: v.version) if earlier else None

    # ---- UC-21 / UC-43 (one) and BR-102 (many) -------------------------------------------------------------------
    def approved_sheet(
        self, sheet: Costsheet, who: str, name: str, confirmation: GpConfirmation | None = None
    ) -> Costsheet:
        return sheet.model_copy(
            update={"status": S.DA_DUYET, "approved_by": who, "approved_by_name": name, "approved_at": utc_now(),
                    "gp_confirmation": confirmation}
        )  # fmt: skip

    def close_on_approval(
        self, sheet: Costsheet, every: Sequence[Costsheet], who: str, name: str
    ) -> tuple[Costsheet, CostsheetHistory | None]:
        """BR-170 b (2026-12-09): an approved costsheet with an OC becomes Đã chốt đơn, unless the OC is already
        closed on another costsheet (then it stays Đã duyệt and the page shows a notice, BR-170 c)."""
        from backend.features.woven_costing.business.workflow_business import WorkflowBusiness

        if sheet.status != S.DA_DUYET or not WorkflowBusiness().closes_on_approval(sheet, every):
            return sheet, None
        closed = sheet.model_copy(update={"status": S.DA_CHOT_DON})
        history = CostsheetHistory(
            costsheet_no=sheet.costsheet_no, version=sheet.version, action=HistoryAction.CLOSE_ORDER, by=who,
            by_name=name, comment=sheet.oc_no,
        )  # fmt: skip
        return closed, history

    def approved_message(self, sheet: Costsheet) -> str:
        """UC-21 output (2026-12-09: closing the order on approval is said too)."""
        if sheet.status == S.DA_CHOT_DON:
            return f"Đã duyệt và chốt đơn costsheet {sheet.costsheet_no} v{sheet.version} với OC {sheet.oc_no}."
        return f"Đã duyệt costsheet {sheet.costsheet_no} v{sheet.version}."

    def approved_job(
        self, job: DyeingJob, who: str, name: str, confirmation: GpConfirmation | None = None
    ) -> DyeingJob:
        return job.model_copy(
            update={"status": S.DA_DUYET, "approved_by": who, "approved_by_name": name, "approved_at": utc_now(),
                    "gp_confirmation": confirmation}
        )  # fmt: skip

    # ---- BR-220 / BR-221 (2026-12-24) ----------------------------------------------------------------------------
    def confirm_low_gp(
        self, document: Costsheet | DyeingJob, warned: bool | None, who: str, name: str, reason: str | None
    ) -> GpConfirmation | None:
        """Refuses a low-GP document the approver was not warned about; returns the record to keep (4.19a), None when
        the GP% reaches the threshold or the caller does not use the warning window."""
        r = document.result
        GpConfirmedRule().check(GpCheck(label=document.label, below=r.gp_below, warned=warned, gp_pct=r.gp_pct,
                                        threshold=r.gp_threshold))  # fmt: skip
        if not r.gp_below or not warned:
            return None
        return GpConfirmation(confirmed_by=who, confirmed_by_name=name, confirmed_at=utc_now(), gp_pct=r.gp_pct,
                              gp_threshold=r.gp_threshold, reason=(reason or "").strip()[:GP_REASON_MAX])  # fmt: skip

    def confirmation_comment(self, confirmation: GpConfirmation) -> str:
        """BR-221: note of the "Duyệt" history line."""
        text = (
            f"Xác nhận duyệt GP dưới ngưỡng: GP% {pct_text(confirmation.gp_pct)} < "
            f"{pct_text(confirmation.gp_threshold)}."
        )
        return f"{text} Lý do: {confirmation.reason}" if confirmation.reason else text

    def approve_history(self, sheet: Costsheet, who: str, name: str, comment: str = "") -> CostsheetHistory:
        return CostsheetHistory(
            costsheet_no=sheet.costsheet_no, version=sheet.version, action=HistoryAction.APPROVE, by=who, by_name=name,
            comment=comment,
        )  # fmt: skip

    def summary(self, approved: int, failed: int, what: str) -> str:
        """BR-102 message: "Đã duyệt N <what>." (+ how many could not be approved)."""
        text = f"Đã duyệt {approved} {what}."
        return f"{text} {failed} phiếu không duyệt được." if failed else text
