"""Members (BR-25, BR-26, BR-40) and holidays (BR-27)."""

import re
from collections import Counter
from collections.abc import Sequence
from typing import Any

from backend.core.base import BaseBusiness, BaseBusinessRule, RuleViolation
from backend.features.so_tasks.business.row_errors import RowErrorBusiness
from backend.features.so_tasks.constants import (
    EMAIL_MAX,
    FULL_NAME_MAX,
    HOLIDAY_NAME_MAX,
    SORT_ORDER_MAX,
    USERNAME_MAX,
)
from backend.features.so_tasks.models.checks import (
    HolidayCheck,
    HolidayRow,
    LeaveCheck,
    MemberCheck,
    MemberRow,
    OwnerLeaveCheck,
)
from backend.features.so_tasks.models.entities import Holiday, Member

EMAIL_PATTERN = re.compile(r"[A-Za-z0-9._%+'-]+@[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)+")


class MemberRule(BaseBusinessRule[MemberCheck]):
    code = "BR-25"
    message = "Tên đăng nhập và họ tên bắt buộc, tên đăng nhập không trùng, email đúng dạng, thứ tự từ 1 đến 999."
    field = "username"

    def is_satisfied_by(self, target: MemberCheck) -> bool:
        return (
            1 <= len(target.username) <= USERNAME_MAX
            and 1 <= len(target.full_name) <= FULL_NAME_MAX
            and not target.username_taken
            and (not target.email or (len(target.email) <= EMAIL_MAX and bool(EMAIL_PATTERN.fullmatch(target.email))))
            and 1 <= target.sort_order <= SORT_ORDER_MAX
        )


class MemberLeaveRule(BaseBusinessRule[LeaveCheck]):
    code = "BR-26"
    message = "Người này còn việc đang mở hoặc việc định kỳ. Hãy giao lại cho người khác trước."
    field = "is_active"

    def is_satisfied_by(self, target: LeaveCheck) -> bool:
        return not target.leaving or target.open_items == 0

    def describe_violation(self, target: LeaveCheck) -> str:
        return (
            f"{target.full_name} còn {target.open_items} việc đang mở hoặc việc định kỳ. "
            "Hãy giao lại cho người khác trước."
        )


class OwnerLeaveRule(BaseBusinessRule[OwnerLeaveCheck]):
    code = "BR-40"
    message = "Người này đang phụ trách dự án. Hãy đổi người phụ trách trước."
    field = "is_lead"

    def is_satisfied_by(self, target: OwnerLeaveCheck) -> bool:
        return not target.leaving or target.projects == 0

    def describe_violation(self, target: OwnerLeaveCheck) -> str:
        return f"{target.full_name} đang phụ trách {target.projects} dự án. Hãy đổi người phụ trách trước."


class HolidayRule(BaseBusinessRule[HolidayCheck]):
    code = "BR-27"
    message = "Ngày nghỉ phải có ngày và tên, và không được trùng ngày."
    field = "date"

    def is_satisfied_by(self, target: HolidayCheck) -> bool:
        return target.day is not None and 1 <= len(target.name) <= HOLIDAY_NAME_MAX and not target.repeated


class MemberBusiness(BaseBusiness[MemberCheck]):
    """Per member id: ``open_items`` = open tasks + active recurring declarations (BR-26), ``owned`` = running
    projects the person is in charge of (BR-40)."""

    def __init__(self, stored: Sequence[Member], open_items: Counter[str], owned: Counter[str] | None = None) -> None:
        self.owned = owned or Counter()
        self.stored = {m.id: m for m in stored}
        self.open_items = open_items

    def rules(self) -> tuple[MemberRule]:
        return (MemberRule(),)

    def changed(self, rows: Sequence[MemberRow]) -> list[Member]:
        """The members to store: every row is right or none is saved (``RowErrors``)."""
        errors = RowErrorBusiness()
        used = [(n, r) for n, r in enumerate(rows, start=1) if r.id or r.username or r.full_name or r.email]
        given = {r.id for _, r in used if r.id}
        logins = Counter(m.login for m in self.stored.values() if m.id not in given)
        logins.update(r.username.casefold() for _, r in used)
        ids = Counter(r.id for _, r in used if r.id)
        result = []
        for number, row in used:
            old = self.stored.get(row.id or "")
            if row.id and (old is None or ids[row.id] > 1):
                missing = "Không tìm thấy thành viên này. Hãy tải lại màn hình."
                errors.add(number, [RuleViolation(rule_code="INPUT", message=missing)])
                continue
            fields = self._fields(row, old)
            check = MemberCheck(
                username=row.username,
                full_name=row.full_name,
                email=row.email,
                sort_order=fields["sort_order"],
                username_taken=logins[row.username.casefold()] > 1,
            )
            leave = LeaveCheck(
                full_name=old.full_name if old else row.full_name,
                leaving=old is not None and old.is_active and not fields["is_active"],
                open_items=self.open_items[old.id] if old else 0,
            )
            owner = OwnerLeaveCheck(
                full_name=leave.full_name,
                leaving=not (fields["is_lead"] and fields["is_active"]),
                projects=self.owned[old.id] if old else 0,
            )
            left = (MemberLeaveRule().evaluate(leave), OwnerLeaveRule().evaluate(owner))
            violations = [*self.collect_violations(check), *(v for v in left if v is not None)]
            errors.add(number, violations)
            if not violations:
                result.append(old.model_copy(update=fields) if old else Member(**fields))
        errors.raise_if_any()
        return result

    @staticmethod
    def _fields(row: MemberRow, old: Member | None) -> dict[str, Any]:
        """An empty cell of a flag or of the order keeps the stored value (new row: the default of section 4.1)."""
        defaults = old or Member(username="-", full_name="-")
        flags = ("receives_reminder", "receives_summary", "receives_weekly", "is_lead", "sort_order", "is_active")
        kept = {f: getattr(defaults, f) if getattr(row, f) is None else getattr(row, f) for f in flags}
        return {"username": row.username, "full_name": row.full_name, "email": row.email, **kept}


class HolidayBusiness(BaseBusiness[HolidayCheck]):
    def rules(self) -> tuple[HolidayRule]:
        return (HolidayRule(),)

    def changed(self, rows: Sequence[HolidayRow], stored: Sequence[Holiday]) -> tuple[list[Holiday], list[str]]:
        """BR-27 (holidays to store, ids to remove): ``rows`` is the complete list."""
        errors = RowErrorBusiness()
        numbered = [(n, r) for n, r in enumerate(rows, start=1) if r.id or r.day or r.name]
        days = Counter(r.day for _, r in numbered)
        for number, row in numbered:
            check = HolidayCheck(day=row.day, name=row.name, repeated=days[row.day] > 1)
            errors.add(number, self.collect_violations(check))
        errors.raise_if_any()
        left = {h.id: h for h in stored}
        result = []
        for _, row in numbered:
            old = left.pop(row.id or "", None)
            fields = {"date": row.day, "name": row.name}
            if old is None:
                result.append(Holiday(**fields))
            elif (old.date, old.name) != (row.day, row.name):
                result.append(old.model_copy(update=fields))
        return result, list(left)
