"""Dates and hours of the calendar: moving a task or a step (BR-48), times that overlap and where they fit (BR-47)."""

import datetime as dt
from collections.abc import Collection, Iterable, Mapping
from decimal import Decimal

from backend.core.base import BaseBusiness, BaseBusinessRule
from backend.core.exceptions import BusinessRuleViolation, InvalidInputError
from backend.features.so_tasks.business.board_business import BoardBusiness, part_order
from backend.features.so_tasks.business.move_business import MoveBusiness
from backend.features.so_tasks.business.task_rules import DurationRule, HoursRule, MovableRule, ReasonRule, to_hours
from backend.features.so_tasks.constants import FREE_PLACE_DAYS, HALF_DAY_MINUTES, QUARTER
from backend.features.so_tasks.exceptions import TimeClashError
from backend.features.so_tasks.models.checks import DateSpan, PartMove
from backend.features.so_tasks.models.clock import DAY_BEGIN, DAY_END, LUNCH_BEGIN, LUNCH_END, WorkSpan, at_minute
from backend.features.so_tasks.models.entities import DateChange, Task
from backend.features.so_tasks.models.enums import DateKind, MoveMode
from backend.features.so_tasks.models.views import ClashView, Draft, WorkPart

ONE_DAY = dt.timedelta(days=1)


class DayEndRule(BaseBusinessRule[WorkSpan | None]):
    code = "BR-45"
    message = "Giờ làm kéo sang ngày hôm sau. Hãy chọn giờ sớm hơn hoặc giảm số giờ."
    field = "start_time"

    def is_satisfied_by(self, target: WorkSpan | None) -> bool:
        return target is None or target.fits_the_day


class StepToMoveRule(BaseBusinessRule[WorkPart]):
    code = "BR-46"
    message = "Bước này đã xong nên không dời ngày được."
    field = "planned_date"

    def is_satisfied_by(self, target: WorkPart) -> bool:
        return target.step is None or not target.step.is_done


class ClashRule(BaseBusinessRule[int]):
    code = "BR-47"
    message = 'Trùng giờ. Hãy chỉnh lại giờ hoặc chọn "Vẫn để trùng".'
    field = "start_time"

    def is_satisfied_by(self, target: int) -> bool:
        return target == 0

    def describe_violation(self, target: int) -> str:
        return f'Trùng giờ với {target} việc. Hãy chỉnh lại giờ hoặc chọn "Vẫn để trùng".'


class ScheduleBusiness(BaseBusiness[WorkSpan | None]):
    def __init__(self, board: BoardBusiness) -> None:
        self.board = board

    def rules(self) -> tuple[DayEndRule]:
        return (DayEndRule(),)

    # ---- moving (BR-48) ----
    def chosen(self, task_ids: Iterable[str], step_ids: Collection[str]) -> list[WorkPart]:
        """The ticked parts, each once; a task with dated steps stands for its next one."""
        parts = {p.id: p for p in map(self.board.current_part, self.board.selected(task_ids))} if task_ids else {}
        for step_id in step_ids:
            parts.setdefault(step_id, self.part_or_raise(step_id))
        return list(parts.values()) or [self.board.current_part(t) for t in self.board.selected([])]

    def part_or_raise(self, part_id: str) -> WorkPart:
        owner = next((s.task_id for s in self.board.data.steps if s.id == part_id), part_id)
        task = self.board.task_or_raise(owner)
        return next((p for p in self.board.parts_of(task) if p.id == part_id), self.board.current_part(task))

    def moved(
        self,
        mode: MoveMode,
        parts: list[WorkPart],
        target: dt.date | None,
        dates: Mapping[str, dt.date],
        reason: str,
        *,
        start: PartMove | None = None,
        hours: float | None = None,
    ) -> Draft:
        """The chosen parts on their new day (only those that really change). ``start`` = also this new start,
        ``hours`` = the duration of those that have none (BR-50)."""
        draft = Draft()
        for part in parts:
            day = dates[part.task.id] if mode == MoveMode.EACH else self._new_date(mode, part, target, start)
            if mode == MoveMode.EACH and day == part.date:
                continue  # a row of the table nobody touched
            begin = start.new_start if start else part.start_time
            length = to_hours(hours) if part.hours is None else None
            if (day, begin) != (part.date, part.start_time) or length:
                DurationRule().check((begin, part.hours or length))
            draft = self._placed(draft, part, day, begin, length)
        self.ensure_reasons(draft, reason)
        return draft

    def adjusted(self, draft: Draft, moves: Iterable[PartMove], reason: str) -> Draft:
        """BR-47 "Lưu tất cả": the parts in the way go to the place chosen for them."""
        for move in moves:
            if move.new_date is None or move.new_start is None:
                raise InvalidInputError("Hãy chọn ngày và giờ mới cho các việc bị trùng.")
            part = ScheduleBusiness(self.board.after(draft)).part_or_raise(move.part_id)
            draft = self._placed(draft, part, move.new_date, move.new_start)
        self.ensure_reasons(draft, reason)
        return draft

    def _placed(
        self, draft: Draft, part: WorkPart, day: dt.date, start: dt.time | None, hours: Decimal | None = None
    ) -> Draft:
        self.board.ensure_editable(part.task, ["steps"] if part.step else ["planned_date"])
        MovableRule().check(part.task)
        StepToMoveRule().check(part)
        if day != part.date and (refused := self.board.day_violation(part.people, day)):
            raise BusinessRuleViolation([refused])
        if (day, start, hours) == (part.date, part.start_time, None):
            return draft
        update = {"planned_date": day, "start_time": start}
        if hours is not None:
            HoursRule().check(hours)
            update["estimated_hours"] = hours
        self.ensure_valid(part.model_copy(update={"start_time": start, "hours": part.hours or hours}).span)
        if part.step:
            steps = {**draft.steps, part.step.id: part.step.model_copy(update=update)}
            return draft.model_copy(update={"steps": steps})
        return draft.model_copy(update={"tasks": {**draft.tasks, part.task.id: part.task.model_copy(update=update)}})

    def _new_date(self, mode: MoveMode, part: WorkPart, target: dt.date | None, start: PartMove | None) -> dt.date:
        """BR-12."""
        if mode != MoveMode.PICK_DATE:
            return self.board.calendar.step(mode, part.date)
        if target is None and start is None:
            raise InvalidInputError("Hãy chọn ngày mới.")
        return target or part.date

    def ensure_reasons(self, draft: Draft, reason: str) -> None:
        """BR-13, last: everything else is right, only the reason may be missing."""
        after = self.board.after(draft)
        for part in self._changed(after, draft):
            old = self._before(part)
            if part.date != (old.date if old else None) and (part.step or old):
                ReasonRule().check(DateSpan(planned_date=part.date, due_date=part.task.due_date, reason=reason))

    def settled(self, draft: Draft, moves: Iterable[PartMove], reason: str, *, allow_clash: bool) -> Draft:
        """What is really stored: the change and the new places of the parts in the way; refused with every overlap
        that is left, unless the user accepts them ("Vẫn để trùng": only the change itself is stored)."""
        if not allow_clash:
            draft = self.adjusted(draft, moves, reason)
        draft = self._shared(draft, reason)
        if not allow_clash:
            clashes = self.clashes(draft)
            if violation := ClashRule().evaluate(len(clashes)):
                raise TimeClashError([violation], clashes)
        return self.followed(draft)

    def _shared(self, draft: Draft, reason: str) -> Draft:
        """BR-61 a step that sends a mail takes the same step of the other tasks along: day, start and hours."""
        before = {s.id: s for s in self.board.data.steps}
        steps = dict(draft.steps)
        for step in draft.steps.values():
            old = before.get(step.id)
            if old is None or not step.email_id:
                continue
            names = ("planned_date", "start_time", "estimated_hours")
            changes = {n: getattr(step, n) for n in names if getattr(step, n) != getattr(old, n)}
            for other in self.board.open_email_steps(step.email_id) if changes else ():
                if other.id == step.id or other.id in draft.removed_steps:
                    continue
                people = self.board.people_of(self.board.tasks[other.task_id], other)
                day = changes.get("planned_date")
                if day not in (None, other.planned_date) and (refused := self.board.day_violation(people, day)):
                    raise BusinessRuleViolation([refused])
                steps[other.id] = steps.get(other.id, other).model_copy(update=changes)
        if steps == draft.steps:
            return draft
        draft = draft.model_copy(update={"steps": steps})
        self.ensure_reasons(draft, reason)
        return draft

    def followed(self, draft: Draft) -> Draft:
        """BR-46 the planned date of a task with dated steps is the day of the next one."""
        after = self.board.after(draft)
        touched = [*draft.tasks, *(s.task_id for s in draft.steps.values())]
        touched += [s.task_id for s in self.board.data.steps if s.id in draft.removed_steps]
        tasks = dict(draft.tasks)
        for task_id in dict.fromkeys(touched):
            task = after.tasks[task_id]
            if after.dated_steps(task_id) and task.planned_date != (day := after.current_part(task).date):
                tasks[task_id] = task.model_copy(update={"planned_date": day})
        return draft.model_copy(update={"tasks": tasks})

    def draft_history(self, draft: Draft, *, reason: str, at: dt.datetime, batch: str) -> list[DateChange]:
        """BR-15, BR-48 every task and step of the draft that had a day before; the date a task takes from its steps
        is no move."""
        before = self.board
        after, viewer = before.after(draft), before.viewer
        lines: list[DateChange] = []
        for task_id, new in draft.tasks.items():
            old = before.tasks.get(task_id)
            if old is None:
                continue
            if before.dated_steps(task_id) or after.dated_steps(task_id):
                new = new.model_copy(update={"planned_date": old.planned_date, "start_time": old.start_time})
            lines += MoveBusiness().history(old, new, reason=reason, viewer=viewer, at=at, batch=batch)
        steps = {s.id: s for s in before.data.steps}
        for step_id, new in draft.steps.items():
            old = steps.get(step_id)
            if new.planned_date is None:
                continue
            if old is None or old.planned_date is None:
                if new.planned_date <= after.tasks[new.task_id].due_date:
                    continue
                old = new  # its first day is after the deadline: kept with its reason (BR-51), but it is no move
            elif (old.planned_date, old.start_time) == (new.planned_date, new.start_time):
                continue
            lines.append(
                DateChange(
                    task_id=new.task_id, step_id=step_id, kind=DateKind.PLANNED, reason=reason.strip(),
                    old_date=old.planned_date, new_date=new.planned_date,
                    old_time=old.start_time, new_time=new.start_time,
                    changed_by=viewer.username, changed_by_name=viewer.name, changed_at=at, batch=batch,
                )
            )  # fmt: skip
        return lines

    # ---- overlaps (BR-47) ----
    def clashes(self, draft: Draft) -> list[ClashView]:
        """The parts whose time is taken by what ``draft`` changes, each with the first free place for it."""
        after = self.board.after(draft)
        changed = [p for p in self._changed(after, draft) if self._is_timed(p) and self._took_time(p)]
        order = {p.id: number for number, p in enumerate(changed)}
        found: dict[str, tuple[WorkPart, WorkPart]] = {}
        others = [p for p in after.parts if self._is_timed(p)]
        for part in changed:
            for other in others:
                later = order.get(other.id, len(order)) > order[part.id]
                if later and other.id not in found and self._collide(part, other):
                    found[other.id] = (other, part)
        taken = [p for p in others if p.id not in found]
        views = []
        for other, part in sorted(found.values(), key=lambda pair: part_order(pair[0])):
            can_edit = after.may_edit(other.task, "steps" if other.step else "planned_date")
            place = self._free_place(other, part, taken) if can_edit else None
            if place is not None:
                taken.append(place)
            views.append(self._clash(after, other, place, can_edit=can_edit))
        return views

    @staticmethod
    def _clash(after: BoardBusiness, part: WorkPart, place: WorkPart | None, *, can_edit: bool) -> ClashView:
        view = after.view(part.task, part)
        return ClashView(
            part_id=part.id,
            title=part.title,
            people_names=view.people_names,
            date=part.date,
            time_text=view.time_text,
            hours=view.part_hours,
            due_date=part.task.due_date,
            can_edit=can_edit,
            new_date=place.date if place else None,
            new_start=place.start_time if place else None,
        )

    def _free_place(self, part: WorkPart, blocker: WorkPart, taken: list[WorkPart]) -> WorkPart | None:
        """BR-47 the first gap after ``blocker`` inside the working hours, today or on the next working days."""
        day, first = blocker.date, blocker.span.end
        for _ in range(FREE_PLACE_DAYS):
            begin = max(DAY_BEGIN, -(-first // QUARTER) * QUARTER)
            busy = [p for p in taken if p.date == day]
            for minute in range(begin, DAY_END, QUARTER):
                place = part.model_copy(update={"date": day, "start_time": at_minute(minute)})
                if self._is_comfortable(place) and not any(self._collide(place, p) for p in busy):
                    return place
            day, first = self.board.calendar.on_or_after(day + ONE_DAY), DAY_BEGIN
        return None

    @staticmethod
    def _is_comfortable(part: WorkPart) -> bool:
        """Inside 8:00-17:00, never starting in the lunch break, across it only when longer than half a day."""
        span, minutes = part.span, int((part.hours or 0) * 60)
        if span.end > DAY_END or LUNCH_BEGIN <= span.begin < LUNCH_END:
            return False
        return minutes > HALF_DAY_MINUTES or not span.begin < LUNCH_BEGIN < span.end

    @staticmethod
    def _is_timed(part: WorkPart) -> bool:
        return part.is_open and part.start_time is not None

    @staticmethod
    def _collide(one: WorkPart, other: WorkPart) -> bool:
        return (
            one.id != other.id
            and not (one.email_id and one.email_id == other.email_id)
            and one.date == other.date
            and bool(set(one.people) & set(other.people))
            and one.span.overlaps(other.span)
        )

    def _before(self, part: WorkPart) -> WorkPart | None:
        task = self.board.tasks.get(part.task.id)
        return next((p for p in self.board.parts_of(task) if p.id == part.id), None) if task else None

    def _took_time(self, part: WorkPart) -> bool:
        """Its day, its hours or its people are not what they were: a new title never asks anything."""
        old = self._before(part)
        return old is None or (old.date, old.start_time, old.hours, old.people) != (
            part.date, part.start_time, part.hours, part.people,
        )  # fmt: skip

    @staticmethod
    def _changed(after: BoardBusiness, draft: Draft) -> list[WorkPart]:
        """The parts of the draft, in the order they were changed."""
        owners = dict.fromkeys([*draft.tasks, *(s.task_id for s in draft.steps.values())])
        parts: dict[str, WorkPart] = {}
        for task_id in owners:
            task: Task = after.tasks[task_id]
            parts |= {p.id: p for p in after.parts_of(task) if task_id in draft.tasks or p.id in draft.steps}
        order = {part_id: number for number, part_id in enumerate([*draft.tasks, *draft.steps])}
        return sorted(parts.values(), key=lambda p: order.get(p.id, len(order)))
