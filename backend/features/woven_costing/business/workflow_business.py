"""BR-30..BR-38 statuses and versions, BR-40 OC, BR-41 costsheet number."""

import re
from collections.abc import Sequence
from decimal import Decimal

from backend.core.base import BaseBusiness, BaseBusinessRule
from backend.features.woven_costing.business.numbers import round_half_up
from backend.features.woven_costing.constants import (
    COSTSHEET_PREFIX,
    COSTSHEET_SEQ_DIGITS,
    MIN_RETURN_REASON,
    OC_PATTERN,
)
from backend.features.woven_costing.models.checks import Check
from backend.features.woven_costing.models.costsheet import APPROVED_STATUSES, OPEN_STATUSES, Costsheet
from backend.features.woven_costing.models.dyeing_job import DyeingJob
from backend.features.woven_costing.models.enums import CostsheetStatus

S = CostsheetStatus
FREE_STATUSES = (CostsheetStatus.HUY, CostsheetStatus.DA_THAY_THE)  # BR-169: their OC may be used again
# BR-30 allowed transitions
TRANSITIONS = {
    S.NHAP: (S.CHO_DUYET, S.HUY),
    S.CHO_DUYET: (S.DA_DUYET, S.TRA_LAI, S.HUY, S.NHAP),  # -> Nháp: recall (UC-49 / UC-50, BR-104)
    S.TRA_LAI: (S.NHAP, S.CHO_DUYET, S.HUY),
    S.DA_DUYET: (S.DA_CHOT_DON, S.HUY, S.DA_THAY_THE),
    S.DA_CHOT_DON: (S.DA_THAY_THE,),
    S.HUY: (),
    S.DA_THAY_THE: (),
}
RECALL_REASON_MAX = 300  # BR-104
_SPACES = re.compile(r"\s+")
_BRACKETS = re.compile(r"\([^)]*\)")


class TransitionRule(BaseBusinessRule[Check]):
    """Target text = current status, other = wanted status."""

    code = "BR-30"
    message = "Không thể chuyển trạng thái costsheet."

    def is_satisfied_by(self, target: Check) -> bool:
        return target.ok

    def describe_violation(self, target: Check) -> str:
        return f'Không thể chuyển costsheet từ "{target.text}" sang "{target.other}".'


class EditableRule(BaseBusinessRule[Check]):
    code = "BR-31"
    message = "Costsheet không sửa được."

    def is_satisfied_by(self, target: Check) -> bool:
        return target.ok

    def describe_violation(self, target: Check) -> str:
        return f"Costsheet đang ở trạng thái {target.text}, không sửa được."


class PendingRule(BaseBusinessRule[Check]):
    code = "BR-32"
    message = "Costsheet không ở trạng thái Chờ duyệt."

    def is_satisfied_by(self, target: Check) -> bool:
        return target.ok


class RecallStatusRule(BaseBusinessRule[Check]):
    """BR-104: only a costsheet / dyeing job order waiting for approval is recalled. Target text = "Costsheet" or
    "Phiếu gia công"."""

    code = "BR-104"
    message = "Costsheet không ở trạng thái Chờ duyệt, không rút lại được."

    def is_satisfied_by(self, target: Check) -> bool:
        return target.ok

    def describe_violation(self, target: Check) -> str:
        return f"{target.text} không ở trạng thái Chờ duyệt, không rút lại được."


class RecallOwnerRule(BaseBusinessRule[Check]):
    code = "BR-104"
    message = "Chỉ người lập phiếu hoặc Phòng SO được rút lại."

    def is_satisfied_by(self, target: Check) -> bool:
        return target.ok


class ReturnReasonRule(BaseBusinessRule[str]):
    code = "BR-33"
    message = "Vui lòng nhập lý do trả lại."
    field = "reason"

    def is_satisfied_by(self, target: str) -> bool:
        return len(target.strip()) >= MIN_RETURN_REASON


class CancelReasonRule(BaseBusinessRule[str]):
    code = "BR-36"
    message = "Vui lòng nhập lý do hủy."
    field = "reason"

    def is_satisfied_by(self, target: str) -> bool:
        return bool(target.strip())


class CancelStatusRule(BaseBusinessRule[Check]):
    code = "BR-36"
    message = "Costsheet đã chốt đơn không hủy được."

    def is_satisfied_by(self, target: Check) -> bool:
        return target.ok


class CloseOrderRule(BaseBusinessRule[Check]):
    code = "BR-36"
    message = "Cần nhập OC trước khi chốt đơn."

    def is_satisfied_by(self, target: Check) -> bool:
        return target.ok


class OneOpenVersionRule(BaseBusinessRule[Check]):
    """Target text = costsheet no, other = open version."""

    code = "BR-37"
    message = "Costsheet đang có phiên bản chưa duyệt. Hãy hoàn tất phiên bản đó trước."

    def is_satisfied_by(self, target: Check) -> bool:
        return target.ok

    def describe_violation(self, target: Check) -> str:
        return f"Costsheet {target.text} đang có phiên bản {target.other} chưa duyệt. Hãy hoàn tất phiên bản đó trước."


class OcFormatRule(BaseBusinessRule[str]):
    """Target = OC after cleaning."""

    code = "BR-40"
    message = "OC sai định dạng. Ví dụ đúng: KDV10-SX-LO-0726-6564.1"
    field = "oc_no"

    def is_satisfied_by(self, target: str) -> bool:
        return bool(re.match(OC_PATTERN, target))

    def describe_violation(self, target: str) -> str:
        return f'OC "{target}" sai định dạng. Ví dụ đúng: KDV10-SX-LO-0726-6564.1'


class OcUniqueRule(BaseBusinessRule[Check]):
    """Target text = OC, other = costsheet number where it is already closed."""

    code = "BR-40"
    message = "OC đã được chốt ở costsheet khác."
    field = "oc_no"

    def is_satisfied_by(self, target: Check) -> bool:
        return target.ok

    def describe_violation(self, target: Check) -> str:
        return f"OC {target.text} đã được chốt ở costsheet {target.other}."


class OcOneCostsheetRule(BaseBusinessRule[Check]):
    """BR-169 (2026-12-09): target text = OC, other = "<costsheet no> (<status>, Sales <name>)"."""

    code = "BR-169"
    message = "OC đang thuộc costsheet khác. Mỗi OC chỉ được ở 1 costsheet."
    field = "oc_no"

    def is_satisfied_by(self, target: Check) -> bool:
        return target.ok

    def describe_violation(self, target: Check) -> str:
        return f"OC {target.text} đang thuộc costsheet {target.other}. Mỗi OC chỉ được ở 1 costsheet."


def oc_key(value: str) -> str:
    """BR-114: OCs compare without spaces, upper case."""
    return "".join((value or "").upper().split())


class WorkflowBusiness(BaseBusiness[Check]):
    def rules(self) -> Sequence[BaseBusinessRule[Check]]:
        return (TransitionRule(),)

    def ensure_transition(self, sheet: Costsheet | DyeingJob, to: CostsheetStatus) -> None:
        """BR-30: only the transitions of the status diagram."""
        ok = to in TRANSITIONS.get(sheet.status, ())
        TransitionRule().check(Check(ok=ok, text=sheet.status.value, other=to.value))

    def ensure_editable(self, sheet: Costsheet | DyeingJob) -> None:
        """BR-31 / BR-38 / BR-39: only Nháp / Trả lại are changed (and recalculated)."""
        EditableRule().check(Check(ok=sheet.is_editable_status, text=sheet.status.value))

    def ensure_pending(self, sheet: Costsheet | DyeingJob) -> None:
        """BR-32."""
        PendingRule().check(Check(ok=sheet.status == CostsheetStatus.CHO_DUYET))

    def ensure_recall(self, sheet: Costsheet | DyeingJob, may_work: bool) -> None:
        """BR-104: waiting for approval, and the user is the owner or has the SO role (``may_work``)."""
        kind = "Phiếu gia công" if isinstance(sheet, DyeingJob) else "Costsheet"
        RecallStatusRule().check(Check(ok=sheet.status == S.CHO_DUYET, text=kind))
        RecallOwnerRule().check(Check(ok=may_work))
        self.ensure_transition(sheet, S.NHAP)

    def recall_reason(self, reason: str | None) -> str:
        """BR-104: optional reason, at most 300 characters."""
        return (reason or "").strip()[:RECALL_REASON_MAX]

    def ensure_return_reason(self, reason: str) -> None:
        """BR-33: at least 5 characters."""
        ReturnReasonRule().check(reason)

    def ensure_cancel(self, sheet: Costsheet | DyeingJob, reason: str) -> None:
        """BR-36: reason required; Đã chốt đơn / Hủy / Đã thay thế cannot be cancelled."""
        CancelStatusRule().check(Check(ok=sheet.status not in (S.DA_CHOT_DON, S.HUY, S.DA_THAY_THE)))
        CancelReasonRule().check(reason)

    def ensure_can_close(self, sheet: Costsheet, oc_no: str) -> None:
        """BR-36: close the order only when Đã duyệt and with a valid OC."""
        self.ensure_transition(sheet, S.DA_CHOT_DON)
        CloseOrderRule().check(Check(ok=bool(oc_no)))

    def open_version(self, versions: list[Costsheet], excluding_id: str = "") -> Costsheet | None:
        """BR-37: the version in Nháp / Chờ duyệt / Trả lại, if any."""
        return next((v for v in versions if v.status in OPEN_STATUSES and v.id != excluding_id), None)

    def ensure_no_open_version(self, versions: list[Costsheet]) -> None:
        """BR-37: one open version at a time; a new version only from the latest approved / closed one."""
        current = self.open_version(versions)
        no = versions[0].costsheet_no if versions else ""
        OneOpenVersionRule().check(Check(ok=current is None, text=no, other=str(current.version) if current else ""))
        latest = max(versions, key=lambda v: v.version) if versions else None
        if latest is not None and latest.status not in APPROVED_STATUSES:
            TransitionRule().check(Check(ok=False, text=latest.status.value, other=S.NHAP.value))

    def clean_oc(self, raw: str) -> str:
        """BR-40: remove spaces, text in brackets and trailing commas."""
        text = _SPACES.sub("", _BRACKETS.sub("", raw or ""))
        return text.rstrip(",;").upper()

    def ensure_oc(self, oc_no: str) -> None:
        OcFormatRule().check(oc_no)

    def ensure_oc_free(self, oc_no: str, sheet: Costsheet, others: list[Costsheet]) -> None:
        """BR-40: one OC is closed on one costsheet only (latest version, Đã chốt đơn)."""
        taken = next(
            (
                o
                for o in others
                if o.oc_no == oc_no and o.status == S.DA_CHOT_DON and o.costsheet_no != sheet.costsheet_no
            ),
            None,
        )
        OcUniqueRule().check(Check(ok=taken is None, text=oc_no, other=taken.costsheet_no if taken else ""))

    def oc_holder(self, oc_no: str, costsheet_no: str, latest: Sequence[Costsheet]) -> Costsheet | None:
        """BR-169: the latest version of ANOTHER costsheet (not Hủy / Đã thay thế) that already carries this OC."""
        key = oc_key(oc_no)
        if not key:
            return None
        return next(
            (o for o in latest
             if o.costsheet_no != costsheet_no and oc_key(o.oc_no) == key and o.status not in FREE_STATUSES),
            None,
        )  # fmt: skip

    def ensure_oc_one_costsheet(self, oc_no: str, costsheet_no: str, latest: Sequence[Costsheet]) -> None:
        """BR-169: one OC on one costsheet, whatever its status (versions of the same costsheet share it); a new
        costsheet passes an empty number."""
        holder = self.oc_holder(oc_no, costsheet_no, latest)
        other = f"{holder.costsheet_no} ({holder.status.value}, Sales {holder.sales_name})" if holder else ""
        OcOneCostsheetRule().check(Check(ok=holder is None, text=oc_no, other=other))

    def closed_elsewhere(self, oc_no: str, sheet: Costsheet, every: Sequence[Costsheet]) -> Costsheet | None:
        """BR-170 c: another costsheet (any version) already Đã chốt đơn with this OC (data saved before 2026-12-09)."""
        key = oc_key(oc_no)
        if not key:
            return None
        return next(
            (o for o in every
             if o.costsheet_no != sheet.costsheet_no and o.status == S.DA_CHOT_DON and oc_key(o.oc_no) == key),
            None,
        )  # fmt: skip

    def closes_on_approval(self, sheet: Costsheet, every: Sequence[Costsheet]) -> bool:
        """BR-170 b: an approved costsheet with an OC closes the order by itself unless the OC is closed elsewhere."""
        return bool(sheet.oc_no) and self.closed_elsewhere(sheet.oc_no, sheet, every) is None

    def main_oc(self, oc_no: str) -> str:
        """BR-40: Main OC = part before the dot."""
        return oc_no.split(".")[0]

    def costsheet_number(self, customer_code: str, year: int, existing: list[str]) -> str:
        """BR-41: CS-<customer code>-YYYY-NNNNN, NNNNN increasing in the year for every customer."""
        sequences = []
        for number in existing:
            parts = number.split("-")
            if len(parts) >= 4 and parts[-2] == str(year) and parts[-1].isdigit():
                sequences.append(int(parts[-1]))
        next_seq = max(sequences, default=0) + 1
        return f"{COSTSHEET_PREFIX}-{customer_code}-{year}-{next_seq:0{COSTSHEET_SEQ_DIGITS}d}"

    def price_signature(self, sheet: Costsheet) -> tuple[Decimal, Decimal, Decimal]:
        """BR-35: sell price and COGS rounded to the dong, GP% rounded to 0.01%."""
        result = sheet.result
        return (
            round_half_up(result.sell_price_vnd),
            round_half_up(result.cogs_vnd),
            round_half_up(result.gp_pct * 100, 2),
        )

    def auto_approves(self, sheet: Costsheet, versions: list[Costsheet]) -> bool:
        """BR-35: version >= 2 is approved automatically when sell price, COGS and GP% equal the last approved one."""
        if sheet.version < 2:
            return False
        approved = [v for v in versions if v.status in APPROVED_STATUSES and v.version < sheet.version]
        if not approved:
            return False
        last = max(approved, key=lambda v: v.version)
        return self.price_signature(sheet) == self.price_signature(last)
