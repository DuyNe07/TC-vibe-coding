"""Who gets which mail in the morning, and with which tasks (UC-18, BR-24, BR-52, BR-55, BR-62)."""

import datetime as dt

from backend.core.base import BaseBusiness
from backend.features.so_tasks.business.board_business import BoardBusiness, part_order
from backend.features.so_tasks.models.entities import Member, Task
from backend.features.so_tasks.models.enums import TaskGroup
from backend.features.so_tasks.models.views import GivenView, PersonDay, PushedView, TaskView, UnsentView

CLASH_DAYS = 7  # BR-55


class MailBusiness(BaseBusiness[Task]):
    def __init__(self, board: BoardBusiness) -> None:
        self.board = board
        own: dict[str, list[Task]] = {m.id: [] for m in board.data.members}
        for task in board.data.tasks:
            for member_id in task.people:
                own.setdefault(member_id, []).append(task)
        self.groups = {member_id: board.day.grouped(tasks) for member_id, tasks in own.items()}

    def is_mail_day(self) -> bool:
        """UC-18 working days only (BR-05)."""
        return self.board.calendar.is_working_day(self.board.today)

    def reminder_receivers(self) -> list[Member]:
        """BR-24 active, with an address, reminders switched on."""
        return [m for m in self.board.team() if m.email and m.receives_reminder]

    def summary_receivers(self) -> list[Member]:
        """BR-24 active, with an address, team summary switched on."""
        return [m for m in self.board.team() if m.email and m.receives_summary]

    def tasks_of(self, member: Member, group: TaskGroup) -> list[TaskView]:
        tasks = self.groups[member.id][group]
        return self.board.day_views(member.id, tasks) if group == TaskGroup.TODAY else self.board.views(tasks)

    def previous_mail_day(self) -> dt.date:
        return self.board.calendar.on_or_before(self.board.today - dt.timedelta(days=1))

    def given_to(self, member: Member, since: dt.datetime, until: dt.datetime) -> list[GivenView]:
        """BR-55 open tasks somebody else gave this person since the last mail."""
        found = []
        for task in self.board.day.ordered(self.board.data.tasks):
            line = next((g for g in reversed(task.given) if g.member_id == member.id), None)
            if line is not None and task.is_open and member.id in task.people and since <= line.at < until:
                found.append(
                    GivenView(
                        title=task.title, by_name=line.by_name, planned_date=task.planned_date, due_date=task.due_date
                    )
                )
        return found

    def clashes_of(self, member: Member) -> list[TaskView]:
        """BR-55 from today to a week later, in their order."""
        mine = self.board.clashes_of.get(member.id, set())
        last = self.board.today + dt.timedelta(days=CLASH_DAYS)
        parts = [p for p in self.board.parts if p.id in mine and self.board.today <= p.date <= last]
        return [self.board.view(p.task, p) for p in sorted(parts, key=part_order)]

    def pushed_for(self, member: Member, since: dt.datetime, until: dt.datetime) -> list[PushedView]:
        """BR-52 what others moved beyond a deadline since the last mail, when it still is there."""
        found = []
        for task in self.board.day.ordered(self.board.data.tasks):
            if not task.is_open or not self._answers_for(member, task):
                continue
            days = {p.id: p for p in self.board.parts_of(task) if p.is_open and p.date > task.due_date}
            latest = {c.step_id or c.task_id: c for c in self.board.pushes(task) if since <= c.changed_at < until}
            for part_id, change in latest.items():
                part = days.get(part_id)
                if part is None or change.changed_by == member.login:
                    continue
                view = self.board.view(task, part)
                found.append(
                    PushedView(
                        title=part.title,
                        project_name=view.project_name,
                        people_names=view.people_names,
                        due_date=task.due_date,
                        new_date=part.date,
                        moved_by=change.changed_by_name,
                        reason=change.reason,
                    )
                )
        return found

    def unsent_for(self, member: Member) -> list[UnsentView]:
        """BR-62 one line for each mail whose day has come and that this person's tasks wait for."""
        found = []
        for email_id in dict.fromkeys(s.email_id for s in self.board.data.steps if s.email_id):
            steps = [
                s
                for s in self.board.open_email_steps(email_id)
                if s.planned_date is not None
                and s.planned_date <= self.board.today
                and member.id in self.board.people_of(self.board.tasks[s.task_id], s)
            ]
            template = self.board.templates.get(steps[0].template_id or "") if steps else None
            if template is not None:
                found.append(UnsentView(name=template.name, date=steps[0].planned_date, task_count=len(steps)))
        return sorted(found, key=lambda u: (u.date, u.name.casefold()))

    def _answers_for(self, member: Member, task: Task) -> bool:
        """BR-52 the person in charge of the project, else every Trưởng phòng / Trưởng team."""
        project = self.board.projects.get(task.project_id or "")
        owner = self.board.members.get(project.owner_id or "") if project else None
        return owner.id == member.id if owner is not None and owner.is_active else member.is_lead

    def people(self) -> list[PersonDay]:
        """Every active member, also without tasks."""
        today = {m.id: self.tasks_of(m, TaskGroup.TODAY) for m in self.board.team()}
        return [
            PersonDay(
                full_name=m.full_name,
                today_count=len(today[m.id]),
                late_count=len(self.groups[m.id][TaskGroup.LATE]),
                today_hours=sum(v.part_hours or 0 for v in today[m.id]),
            )
            for m in self.board.team()
        ]

    def late_tasks(self) -> list[TaskView]:
        return self.board.views(self.board.day.ordered(t for t in self.board.data.tasks if self.board.day.is_late(t)))
