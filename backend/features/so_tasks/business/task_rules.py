"""Rules on the values of a task: BR-01, BR-02, BR-03, BR-05, BR-06, BR-13, BR-14, BR-22."""

import datetime as dt
import math
from collections.abc import Iterable
from decimal import ROUND_HALF_UP, Decimal

from backend.core.base import BaseBusinessRule
from backend.core.exceptions import InvalidInputError
from backend.features.so_tasks.constants import (
    DESCRIPTION_MAX,
    HOURS_MAX,
    REASON_MAX,
    REASON_MIN,
    TITLE_MAX,
    TITLE_MIN,
)
from backend.features.so_tasks.exceptions import ReasonRequiredError
from backend.features.so_tasks.models.checks import Assignment, CategoryChoice, DateSpan, TeamChoice
from backend.features.so_tasks.models.entities import Task
from backend.features.so_tasks.models.enums import ProjectStatus, TaskCategory

STAFF_ONLY = "Bạn chỉ giao được việc cho mình và cho nhân viên, trong dự án mình tạo."


class TitleRule(BaseBusinessRule[str]):
    code = "BR-01"
    message = "Tên việc phải có từ 3 đến 200 ký tự (việc định kỳ tối đa 180 ký tự)."
    field = "title"

    def __init__(self, longest: int = TITLE_MAX) -> None:
        self.longest = longest

    def is_satisfied_by(self, target: str) -> bool:
        return TITLE_MIN <= len(target.strip()) <= self.longest


class CategoryRule(BaseBusinessRule[CategoryChoice]):
    code = "BR-02"
    message = "Hãy chọn dự án đang làm cho việc loại Dự án."
    field = "category"

    def is_satisfied_by(self, target: CategoryChoice) -> bool:
        if self._touches_recurring(target):
            return target.category == target.previous
        if target.category == TaskCategory.PROJECT:
            return target.project is not None and target.project.status == ProjectStatus.ACTIVE
        return True

    def describe_violation(self, target: CategoryChoice) -> str:
        if self._touches_recurring(target):
            return "Việc loại Định kỳ do ứng dụng tạo ra, không chọn tay và không đổi sang loại khác."
        return self.message

    @staticmethod
    def _touches_recurring(target: CategoryChoice) -> bool:
        return TaskCategory.RECURRING in (target.category, target.previous)


class AssignmentRule(BaseBusinessRule[Assignment]):
    code = "BR-03"
    message = "Bạn chỉ được thêm việc cho mình, trong dự án mình tham gia."
    field = "assignee_id"

    def is_satisfied_by(self, target: Assignment) -> bool:
        if target.assignee is None or not target.assignee.is_active:
            return False
        if target.viewer.is_manager:
            return True
        mine = target.assignee.id == target.viewer.member_id
        if target.plans_project:
            return mine or not target.assignee.is_lead
        return mine and not target.foreign_project

    def describe_violation(self, target: Assignment) -> str:
        if target.viewer.is_manager:
            return "Người làm phải là thành viên đang làm. Hãy chọn người khác."
        if target.plans_project:
            return STAFF_ONLY
        return self.message


class CoWorkerRule(BaseBusinessRule[TeamChoice]):
    code = "BR-41"
    message = "Người cùng làm phải là thành viên đang làm, không trùng với người làm chính."
    field = "co_worker_ids"

    def is_satisfied_by(self, target: TeamChoice) -> bool:
        return self._are_right(target) and self._may_choose(target)

    def describe_violation(self, target: TeamChoice) -> str:
        return STAFF_ONLY if self._are_right(target) else self.message

    @staticmethod
    def _are_right(target: TeamChoice) -> bool:
        everybody = [target.assignee_id, *target.chosen]
        added = [m for m in target.changed if m is None or m.id in target.chosen]
        return len(set(everybody)) == len(everybody) and all(m is not None and m.is_active for m in added)

    @staticmethod
    def _may_choose(target: TeamChoice) -> bool:
        """BR-39 a member only in their own project, and never a Trưởng phòng / Trưởng team."""
        if target.viewer.is_manager or not target.changed:
            return True
        me = target.viewer.member_id
        return target.plans_project and all(m is None or m.id == me or not m.is_lead for m in target.changed)


class WorkingDayRule(BaseBusinessRule[dt.date]):
    code = "BR-05"
    message = "Ngày kế hoạch phải là ngày làm việc. Hãy chọn ngày khác."
    field = "planned_date"

    def __init__(self, holidays: Iterable[dt.date] = ()) -> None:
        self.holidays = frozenset(holidays)

    def is_satisfied_by(self, target: dt.date) -> bool:
        return target.weekday() < 5 and target not in self.holidays

    def describe_violation(self, target: dt.date) -> str:
        return f"Ngày {target:%d/%m/%Y} không phải ngày làm việc. Hãy chọn ngày khác."


class DueAfterPlanRule(BaseBusinessRule[DateSpan]):
    code = "BR-06"
    message = "Deadline phải bằng hoặc sau ngày kế hoạch."
    field = "due_date"

    def is_satisfied_by(self, target: DateSpan) -> bool:
        return target.due_date >= target.planned_date


class ReasonRule(BaseBusinessRule[DateSpan]):
    """Checked only when the planned date changes; ``check`` raises the error the page answers with a small window."""

    code = "BR-13"
    message = "Ngày mới nằm sau deadline. Hãy ghi lý do (từ 3 đến 500 ký tự)."
    field = "reason"

    def is_satisfied_by(self, target: DateSpan) -> bool:
        length = len(target.reason.strip())
        if target.planned_date <= target.due_date:
            return length <= REASON_MAX
        return REASON_MIN <= length <= REASON_MAX

    def describe_violation(self, target: DateSpan) -> str:
        if target.planned_date <= target.due_date:
            return f"Lý do tối đa {REASON_MAX} ký tự."
        return self.message

    def check(self, target: DateSpan) -> None:
        violation = self.evaluate(target)
        if violation is not None:
            raise ReasonRequiredError([violation])


class MovableRule(BaseBusinessRule[Task]):
    code = "BR-14"
    message = "Việc đã xong hoặc đã hủy nên không dời ngày được."
    field = "planned_date"

    def is_satisfied_by(self, target: Task) -> bool:
        return target.is_open

    def describe_violation(self, target: Task) -> str:
        return f"Việc '{target.title}' đã xong hoặc đã hủy nên không dời ngày được."


class StepDatesRule(BaseBusinessRule[int]):
    """``target`` = how many steps of the task have a day."""

    code = "BR-46"
    message = "Việc này đã xếp ngày cho từng bước. Hãy đổi ngày ở bước."
    field = "planned_date"

    def is_satisfied_by(self, target: int) -> bool:
        return target == 0


class StepHoursRule(BaseBusinessRule[Decimal | None]):
    """``target`` = the hours of the steps of the task."""

    code = "BR-46"
    message = "Số giờ của việc này là tổng số giờ các bước. Hãy sửa số giờ ở bước."
    field = "estimated_hours"

    def is_satisfied_by(self, target: Decimal | None) -> bool:
        return target is None


class DurationRule(BaseBusinessRule[tuple[dt.time | None, float | None]]):
    """(start, hours) of a task or a step."""

    code = "BR-50"
    message = "Hãy chọn thời lượng cho việc có giờ bắt đầu."
    field = "estimated_hours"

    def is_satisfied_by(self, target: tuple[dt.time | None, float | None]) -> bool:
        return target[0] is None or bool(target[1])


class HoursRule(BaseBusinessRule[Decimal | None]):
    code = "BR-22"
    message = "Số giờ dự kiến phải lớn hơn 0 và không quá 200."
    field = "estimated_hours"

    def is_satisfied_by(self, target: Decimal | None) -> bool:
        return target is None or 0 < target <= HOURS_MAX


def to_hours(value: float | None) -> Decimal | None:
    """Typed hours -> 2 decimals (section 4.3). An empty table cell (NaN) is no value; absurd values stay invalid."""
    if value is None or math.isnan(value):
        return None
    clamped = min(max(value, -1_000_000.0), 1_000_000.0)
    return Decimal(str(clamped)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def ensure_length(label: str, text: str, longest: int) -> None:
    """Length limits of section 4 that no BR covers."""
    if len(text.strip()) > longest:
        raise InvalidInputError(f"{label} tối đa {longest} ký tự.")


def ensure_description(text: str) -> None:
    ensure_length("Mô tả", text, DESCRIPTION_MAX)
