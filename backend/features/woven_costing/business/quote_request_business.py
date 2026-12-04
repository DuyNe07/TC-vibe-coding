"""BR-144 quote requests of Sales to the TCDN dyeing plant (phase 2, 2026-12-03): numbers, routing, statuses, the
check before sending a document for approval, and writing the answered price into the document."""

from collections.abc import Sequence
from datetime import date

from backend.core.base import BaseBusiness, BaseBusinessRule
from backend.features.woven_costing.constants import MIN_RETURN_REASON
from backend.features.woven_costing.models.checks import Check
from backend.features.woven_costing.models.cost_items import CostItems
from backend.features.woven_costing.models.costsheet_input import ExtraCost, QuotePick, TcdnDyeingInput
from backend.features.woven_costing.models.enums import (
    OPEN_REQUEST_STATUSES,
    QuoteKind,
    QuoteRequestKind,
    QuoteRequestStatus,
    RoleCode,
)
from backend.features.woven_costing.models.quote_request import TARGET_EXTRA_COST, QuoteRequest

ANSWERERS = {
    QuoteRequestKind.CHEMICAL: RoleCode.TCDN_BAO_GIA_HC.value,
    QuoteRequestKind.PROCESS: RoleCode.TCDN_BAO_GIA_QT.value,
}
HEAD_ROLES = (RoleCode.TRUONG_NGANH_TCDN.value, RoleCode.SO.value)


class OpenRequestRule(BaseBusinessRule[Check]):
    code = "BR-144"
    message = "Phiếu còn yêu cầu báo giá chưa có giá."

    def is_satisfied_by(self, target: Check) -> bool:
        return not target.items

    def describe_violation(self, target: Check) -> str:
        return (f"Phiếu còn yêu cầu báo giá {', '.join(target.items)} chưa có giá. "
                "Chờ ngành TCDN báo giá hoặc hủy yêu cầu.")  # fmt: skip


class RequestStatusRule(BaseBusinessRule[Check]):
    code = "BR-144"
    message = "Yêu cầu báo giá không ở trạng thái cho phép thao tác này."

    def is_satisfied_by(self, target: Check) -> bool:
        return target.ok

    def describe_violation(self, target: Check) -> str:
        return f"Yêu cầu {target.text} đang ở trạng thái {target.other}, không thực hiện được thao tác này."


class RejectReasonRule(BaseBusinessRule[Check]):
    code = "BR-144"
    message = "Vui lòng nhập lý do từ chối."

    def is_satisfied_by(self, target: Check) -> bool:
        return target.ok


class AnswerRoleRule(BaseBusinessRule[Check]):
    code = "BR-145"
    message = "Bạn không có quyền trả lời yêu cầu báo giá này."

    def is_satisfied_by(self, target: Check) -> bool:
        return target.ok


class QuoteRequestBusiness(BaseBusiness[QuoteRequest]):
    def rules(self) -> Sequence[BaseBusinessRule[QuoteRequest]]:
        return ()

    def next_number(self, day: date, numbers: Sequence[str]) -> str:
        prefix = f"YCBG-{day:%Y}-"
        used = [int(n[len(prefix) :]) for n in numbers if n.startswith(prefix) and n[len(prefix) :].isdigit()]
        return f"{prefix}{max(used, default=0) + 1:05d}"

    def kind_of(self, target: str) -> QuoteRequestKind:
        """BR-144: the extra cost / "báo giá riêng" -> Quy trình; a stage / feature / special dye -> Hóa chất."""
        return QuoteRequestKind.PROCESS if target == TARGET_EXTRA_COST else QuoteRequestKind.CHEMICAL

    def can_answer(self, roles: frozenset[str], request: QuoteRequest) -> bool:
        return ANSWERERS[request.kind] in roles or RoleCode.SO.value in roles

    def visible(self, roles: frozenset[str], request: QuoteRequest) -> bool:
        """Screen 15: the head of the plant and SO see every request, a quoter the requests of his kind."""
        return bool(roles & set(HEAD_ROLES)) or ANSWERERS[request.kind] in roles

    def ensure_answerer(self, roles: frozenset[str], request: QuoteRequest) -> None:
        AnswerRoleRule().check(Check(ok=self.can_answer(roles, request)))

    def open_numbers(self, requests: Sequence[QuoteRequest], doc_id: str) -> list[str]:
        return [r.request_no for r in requests if r.doc_id == doc_id and r.status in OPEN_REQUEST_STATUSES]

    def ensure_none_open(self, requests: Sequence[QuoteRequest], doc_id: str) -> None:
        """BR-144: a document with a request still waiting is saved as draft but not sent for approval."""
        numbers = self.open_numbers(requests, doc_id)
        OpenRequestRule().check(Check(ok=not numbers, items=numbers))

    def open_errors(self, requests: Sequence[QuoteRequest], doc_id: str) -> list[str]:
        numbers = self.open_numbers(requests, doc_id)
        return [OpenRequestRule().describe_violation(Check(ok=False, items=numbers))] if numbers else []

    def ensure_status(self, request: QuoteRequest, allowed: Sequence[QuoteRequestStatus]) -> None:
        RequestStatusRule().check(Check(ok=request.status in allowed, text=request.request_no,
                                        other=request.status.value))  # fmt: skip

    def ensure_reason(self, reason: str) -> str:
        text = (reason or "").strip()
        RejectReasonRule().check(Check(ok=len(text) >= MIN_RETURN_REASON))
        return text

    # ---- BR-144: the answered price written into the document ------------------------------------------------------
    def apply(self, tcdn: TcdnDyeingInput, request: QuoteRequest, pick: QuotePick) -> TcdnDyeingInput | None:
        """The TCDN input with the price of the answer on the requested line; None when the line is gone."""
        if request.target == TARGET_EXTRA_COST:
            items = pick.items or CostItems()
            name = f"{pick.code} {request.tcfno}".strip()
            return tcdn.model_copy(update={"extra_cost": ExtraCost(name=name, items=items), "item_quote": pick})
        if request.quote_kind == QuoteKind.DYE:
            if not tcdn.special_dye:
                return None
            return tcdn.model_copy(update={"special_dye_chemical_price": pick.price, "special_dye_quote": pick})
        if request.quote_kind == QuoteKind.FEATURE:
            features = list(tcdn.special_features)
            index = self._index([f.name for f in features], request)
            if index is None:
                return None
            features[index] = features[index].model_copy(update={"amount": pick.price, "quote": pick})
            return tcdn.model_copy(update={"special_features": features})
        stages = list(tcdn.extra_stages)
        index = self._index([s.name for s in stages], request)
        if index is None:
            return None
        stages[index] = stages[index].model_copy(update={"chemical_price": pick.price, "quote": pick})
        return tcdn.model_copy(update={"extra_stages": stages})

    def _index(self, names: list[str], request: QuoteRequest) -> int | None:
        wanted = request.target.strip().casefold()
        i = request.target_index
        if i is not None and 0 <= i < len(names) and names[i].strip().casefold() == wanted:
            return i
        return next((n for n, name in enumerate(names) if name.strip().casefold() == wanted), None)
