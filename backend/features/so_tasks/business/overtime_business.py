"""Overtime: who declares which hours of which day (BR-53)."""

from decimal import Decimal

from backend.core.base import BaseBusiness, BaseBusinessRule
from backend.core.exceptions import InvalidInputError
from backend.features.so_tasks.business.board_business import BoardBusiness
from backend.features.so_tasks.business.schedule_business import DayEndRule
from backend.features.so_tasks.business.task_rules import ensure_length, to_hours
from backend.features.so_tasks.exceptions import OvertimeNotFoundError
from backend.features.so_tasks.models.checks import OvertimeAccess, OvertimeDay, OvertimeLeave, OvertimeValues
from backend.features.so_tasks.models.clock import DAY_BEGIN, DAY_END, WorkSpan
from backend.features.so_tasks.models.entities import Overtime

NOTE_MAX = 200
HOURS_LIMIT = Decimal(16)


class OvertimeAccessRule(BaseBusinessRule[OvertimeAccess]):
    code = "BR-53"
    message = "Bạn chỉ khai được tăng ca cho mình."
    field = "member_id"

    def is_satisfied_by(self, target: OvertimeAccess) -> bool:
        viewer = target.viewer
        return viewer.is_manager or (viewer.member_id is not None and viewer.member_id == target.member_id)


class OvertimeRule(BaseBusinessRule[OvertimeDay]):
    code = "BR-53"
    message = "Tăng ca ngày thường phải nằm ngoài 8:00-17:00."
    field = "start_time"

    def is_satisfied_by(self, target: OvertimeDay) -> bool:
        span = WorkSpan(start=target.start_time, hours=target.hours)
        return not target.working_day or span.end <= DAY_BEGIN or span.begin >= DAY_END


class OvertimeLeaveRule(BaseBusinessRule[OvertimeLeave]):
    code = "BR-53"
    message = "Ngày này còn việc. Hãy dời việc sang ngày khác trước."
    field = "date"

    def is_satisfied_by(self, target: OvertimeLeave) -> bool:
        return target.left == 0

    def describe_violation(self, target: OvertimeLeave) -> str:
        return f"Ngày {target.overtime.date:%d/%m/%Y} còn {target.left} việc. Hãy dời việc sang ngày khác trước."


class OvertimeBusiness(BaseBusiness[OvertimeDay]):
    def __init__(self, board: BoardBusiness) -> None:
        self.board = board
        self.stored = {o.id: o for o in board.data.overtime}

    def rules(self) -> tuple[OvertimeRule]:
        return (OvertimeRule(),)

    def changed(self, values: OvertimeValues) -> Overtime:
        """BR-53 the overtime to store."""
        board, old = self.board, self._declared(values.id) if values.id else None
        member_id = values.member_id or (old.member_id if old else board.viewer.member_id)
        for person in {member_id, old.member_id if old else member_id}:
            OvertimeAccessRule().check(OvertimeAccess(viewer=board.viewer, member_id=person))
        member = board.members.get(member_id or "")
        if member is None or not member.is_active:
            raise InvalidInputError("Hãy chọn người tăng ca trong các thành viên đang làm.")
        if values.day is None or values.start_time is None:
            raise InvalidInputError("Hãy chọn ngày và giờ bắt đầu tăng ca.")
        hours = to_hours(values.hours)
        if hours is None or not 0 < hours <= HOURS_LIMIT:
            raise InvalidInputError("Hãy chọn thời lượng tăng ca, tối đa 16 giờ.")
        ensure_length("Ghi chú", values.note, NOTE_MAX)
        self.ensure_valid(
            OvertimeDay(
                start_time=values.start_time,
                hours=float(hours),
                working_day=board.calendar.is_working_day(values.day),
            )
        )
        DayEndRule().check(WorkSpan(start=values.start_time, hours=float(hours)))
        same = board.overtime.get((member.id, values.day))
        if same is not None and (old is None or same.id != old.id):
            raise InvalidInputError(f"Ngày {values.day:%d/%m/%Y} đã khai tăng ca. Hãy sửa dòng đã có.")
        if old is not None and (old.member_id, old.date) != (member.id, values.day):
            self.ensure_free(old)
        fields = {
            "member_id": member.id,
            "date": values.day,
            "start_time": values.start_time,
            "hours": hours,
            "note": values.note.strip(),
            "declared_by": board.viewer.name,
        }
        return old.model_copy(update=fields) if old else Overtime(**fields)

    def removable(self, overtime_id: str) -> Overtime:
        old = self._declared(overtime_id)
        OvertimeAccessRule().check(OvertimeAccess(viewer=self.board.viewer, member_id=old.member_id))
        self.ensure_free(old)
        return old

    def ensure_free(self, item: Overtime) -> None:
        """BR-53 a day off keeps its overtime while this person still has work on it."""
        if self.board.calendar.is_working_day(item.date):
            return
        left = [p for p in self.board.parts if p.is_open and p.date == item.date and item.member_id in p.people]
        OvertimeLeaveRule().check(OvertimeLeave(overtime=item, left=len(left)))

    def _declared(self, overtime_id: str) -> Overtime:
        if overtime_id not in self.stored:
            raise OvertimeNotFoundError()
        return self.stored[overtime_id]
