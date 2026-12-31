"""BR-235..BR-237 (yarn names SO joins) and BR-240 (SO / PD decide the standard source), 2026-12-30."""

from collections.abc import Sequence

from backend.core.base import BaseBusiness, BaseBusinessRule, utc_now
from backend.core.exceptions import ConflictError
from backend.features.woven_costing.models.checks import Check
from backend.features.woven_costing.models.enums import FabricSource, YarnNameAction, YarnPairStatus
from backend.features.woven_costing.models.fabric_source import FILE_SOURCES, FabricSet, missing_of, other_source
from backend.features.woven_costing.models.standard_source import StandardChoice, StandardSource, data_mark
from backend.features.woven_costing.models.yarn_names import YarnNamePair, YarnNames, yarn_core, yarn_counts

MIN_REASON = 5
S = YarnPairStatus


class _TextRule(BaseBusinessRule[Check]):
    """Target text = the sentence shown."""

    code = "BR-240"
    message = "Dữ liệu chưa hợp lệ."

    def is_satisfied_by(self, target: Check) -> bool:
        return target.ok

    def describe_violation(self, target: Check) -> str:
        return target.text or self.message


class StandardChoiceRule(_TextRule):
    code = "BR-240"


class YarnNameRule(_TextRule):
    code = "BR-235"


class YarnCountRule(_TextRule):
    code = "BR-236"


class YarnReasonRule(_TextRule):
    code = "BR-237"


class StandardBusiness(BaseBusiness[Check]):
    def rules(self) -> Sequence[BaseBusinessRule[Check]]:
        return (StandardChoiceRule(),)

    # ---- BR-240 ------------------------------------------------------------------------------------------------------
    def decide(
        self, fabrics: FabricSet | None, code: str, source: FabricSource, current: StandardChoice | None, seen: str,
        ruled: StandardSource | None, reason: str, who: tuple[str, str],
    ) -> StandardChoice | None:  # fmt: skip
        """The decision to store; None when nothing changes."""
        if (current.id if current else "") != seen:
            raise ConflictError(f"Mã {code} vừa được người khác chốt. Vui lòng mở lại.")
        rule = StandardChoiceRule()
        both = fabrics is not None and fabrics.has_both and source in FILE_SOURCES
        rule.check(Check(ok=both, text=f"Mã {code} không có cả hai nguồn WFX và Peace nên không cần chốt."))
        assert fabrics is not None  # guarded by the rule above
        mark = data_mark(fabrics)
        if current is not None and current.source == source and current.data_mark == mark:
            return None
        changed = current is not None and current.source != source
        rule.check(Check(ok=not changed or len(reason.strip()) >= MIN_REASON,
                         text="Vui lòng nhập lý do đổi nguồn (ít nhất 5 ký tự)."))  # fmt: skip
        return StandardChoice(tcfno=code, source=source, reason=reason.strip(), data_mark=mark, decided_by=who[0],
                              decided_by_name=who[1], gap_pct=ruled.gap_pct if ruled else None)  # fmt: skip

    def lacking(self, fabrics: FabricSet | None, source: FabricSource) -> str:
        """The chosen source lacks numbers the other one has: SO / PD are asked again."""
        mine, theirs = (fabrics.of(source), fabrics.of(other_source(source))) if fabrics else (None, None)
        if mine is None or theirs is None or not missing_of(mine) or missing_of(theirs):
            return ""
        return f"{mine.tcfno}: {source} thiếu {', '.join(missing_of(mine))}, {theirs.source} có đủ."

    # ---- BR-235..BR-237 ----------------------------------------------------------------------------------------------
    def new_pair(self, a: str, b: str, stored: list[YarnNamePair], *, is_so: bool, confirmed: bool, tcfno: str,
                 file_name: str, who: tuple[str, str]) -> YarnNamePair | None:  # fmt: skip
        """UC-115 / UC-117: a pair to store; None = Sales sent it before and it still waits."""
        a, b = " ".join(a.split()), " ".join(b.split())
        names = YarnNameRule()
        names.check(Check(ok=bool(yarn_core(a) and yarn_core(b)), text="Vui lòng nhập đủ hai tên sợi."))
        names.check(Check(ok=max(len(a), len(b)) <= 200, text="Tên sợi dài quá 200 ký tự."))
        names.check(Check(ok=yarn_core(a) != yarn_core(b), text="Hai tên này app đã coi là một sợi, không cần ghép."))
        old = max((p for p in stored if p.joins(a, b)), key=lambda p: p.updated_at, default=None)
        joined = YarnNames.of(stored)
        names.check(Check(ok=joined.canon(a) != joined.canon(b),
                          text=f"Cặp tên này đã có trong danh sách ({S.ACTIVE})."))  # fmt: skip
        waiting = old is not None and old.status == S.WAITING
        if waiting and not is_so:
            return None
        first, second = yarn_counts(a), yarn_counts(b)
        differ = first != second
        numbers = " / ".join(", ".join(x) or "không có số" for x in (first, second))
        YarnCountRule().check(Check(ok=not differ or (is_so and confirmed), text=(
            f"Hai tên khác chi số ({numbers}). " + ("Hãy tích xác nhận nếu vẫn là cùng một sợi." if is_so
                                                    else "Khác chi số là khác sợi nên không gửi được."))))  # fmt: skip
        update = {"status": S.ACTIVE if is_so else S.WAITING, "different_count": differ, "reason": ""}
        decided = {"decided_by": who[0], "decided_by_name": who[1], "decided_at": utc_now()} if is_so else {}
        if waiting and old is not None:  # SO adds a pair that waits: it is the answer
            return old.model_copy(update=update | decided)
        return YarnNamePair(name_a=a, name_b=b, tcfno=tcfno, file_name=file_name[:300], requested_by=who[0],
                            requested_by_name=who[1], **update, **decided)  # fmt: skip

    def answer(self, pair: YarnNamePair, action: YarnNameAction, reason: str, who: tuple[str, str]) -> YarnNamePair:
        """UC-116 (accept / reject a waiting pair), UC-117 (remove one in use)."""
        wanted = S.ACTIVE if action == YarnNameAction.REMOVE else S.WAITING
        if pair.status != wanted:
            raise ConflictError("Cặp này vừa được người khác trả lời. Vui lòng mở lại.")
        reject = action == YarnNameAction.REJECT
        YarnReasonRule().check(Check(ok=not reject or len(reason.strip()) >= MIN_REASON,
                                     text="Vui lòng nhập lý do (ít nhất 5 ký tự)."))  # fmt: skip
        status = {YarnNameAction.ACCEPT: S.ACTIVE, YarnNameAction.REJECT: S.REJECTED,
                  YarnNameAction.REMOVE: S.REMOVED}[action]  # fmt: skip
        return pair.model_copy(update={"status": status, "reason": reason.strip(), "decided_by": who[0],
                                       "decided_by_name": who[1], "decided_at": utc_now()})  # fmt: skip
