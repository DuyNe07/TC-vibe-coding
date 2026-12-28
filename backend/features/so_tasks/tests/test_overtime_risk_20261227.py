"""Extension 2026-12-27: durations and steps of a new task (BR-50), "Dự kiến trễ" (BR-51, BR-52), overtime (BR-53,
BR-54), what the morning mail adds (BR-55). AC-104 .. AC-118."""

import datetime as dt
from io import BytesIO

import pytest
from openpyxl import load_workbook

from backend.core.base import EmptyRequest
from backend.core.exceptions import AppError
from backend.features.so_tasks.business.board_business import BoardBusiness
from backend.features.so_tasks.business.mail_business import MailBusiness
from backend.features.so_tasks.dto.overview_dto import OverviewRequest
from backend.features.so_tasks.dto.project_dto import GetProjectsRequest
from backend.features.so_tasks.dto.recurring_dto import RecurringStepDTO, SaveRecurringRequest
from backend.features.so_tasks.dto.settings_dto import HolidayInputDTO, OvertimeInputDTO, SaveHolidaysRequest
from backend.features.so_tasks.dto.task_dto import (
    GetTaskRequest,
    ListMyTasksRequest,
    MoveTasksRequest,
    StepInputDTO,
    UpdateTaskRequest,
)
from backend.features.so_tasks.dto.week_dto import GetWeekRequest
from backend.features.so_tasks.models.clock import DURATIONS, duration_text, parse_day
from backend.features.so_tasks.models.entities import DateChange, Task, TaskStep
from backend.features.so_tasks.models.enums import MoveMode, RepeatKind, TaskCategory, TaskStatus
from backend.features.so_tasks.repositories.master_repositories import (
    HolidayRepository,
    MemberRepository,
    OvertimeRepository,
    ProjectRepository,
)
from backend.features.so_tasks.repositories.task_repositories import (
    DateChangeRepository,
    TaskRepository,
    TaskStepRepository,
)
from backend.features.so_tasks.repositories.workspace_data import load_workspace, mail_time
from backend.features.so_tasks.services.add_task_service import AddTaskService
from backend.features.so_tasks.services.export_overview_service import ExportOverviewService
from backend.features.so_tasks.services.get_overview_service import GetOverviewService
from backend.features.so_tasks.services.get_projects_service import GetProjectsService
from backend.features.so_tasks.services.get_task_service import GetTaskService
from backend.features.so_tasks.services.get_week_service import GetWeekService
from backend.features.so_tasks.services.list_my_tasks_service import ListMyTasksService
from backend.features.so_tasks.services.move_tasks_service import MoveTasksService
from backend.features.so_tasks.services.save_holidays_service import SaveHolidaysService
from backend.features.so_tasks.services.save_recurring_service import SaveRecurringService
from backend.features.so_tasks.services.send_morning_mail_service import SendMorningMailService
from backend.features.so_tasks.services.undo_last_move_service import UndoLastMoveService
from backend.features.so_tasks.services.update_task_service import UpdateTaskService
from backend.features.so_tasks.tests.helpers import (
    TODAY,
    add_request,
    d,
    history,
    holiday,
    login,
    move,
    project,
    start,
    stored,
    task,
)

TUE, WED, THU, FRI, SAT = (d(n, 1) for n in range(5, 10))
NO_DURATION = "Hãy chọn thời lượng cho việc có giờ bắt đầu."


@pytest.fixture(autouse=True)
def _start():
    start()
    holiday(d(1, 1), "Tết Dương lịch")
    leads = [m.model_copy(update={"is_lead": True}) for m in MemberRepository().list_all() if m.id in ("sep", "lead")]
    MemberRepository().save_many(leads)
    yield
    login(None)


def at(hour: int, minute: int = 0) -> dt.time:
    return dt.time(hour, minute)


def refused(call, message: str) -> None:
    with pytest.raises(AppError) as caught:
        call()
    assert message in caught.value.message


def add(today: dt.date = TODAY, **fields) -> Task:
    before = {t.id for t in TaskRepository().list_all()}
    AddTaskService(today).handle(add_request(**{"assignee_id": "chi", "due_date": d(28, 1), **fields}))
    return next(t for t in TaskRepository().list_all() if t.id not in before)


def update(item: Task, today: dt.date = TODAY, **changes) -> None:
    now = stored(item)
    names = (
        "title",
        "description",
        "category",
        "project_id",
        "assignee_id",
        "planned_date",
        "start_time",
        "due_date",
        "priority",
    )
    values = {n: getattr(now, n) for n in names} | {"estimated_hours": now.estimated_hours} | changes
    UpdateTaskService(today).handle(UpdateTaskRequest(task_id=item.id, **values))


def extra(day: dt.date | None, begin: int, hours: float | None, **fields) -> None:
    typed = OvertimeInputDTO(date=day, start_time=at(begin), hours=hours, **fields)
    SaveHolidaysService(TODAY).handle(SaveHolidaysRequest(overtime=typed))


def drop(overtime_id: str) -> None:
    SaveHolidaysService(TODAY).handle(SaveHolidaysRequest(removed_overtime=overtime_id))


def week(day: dt.date, **fields):
    return GetWeekService(TODAY).handle(GetWeekRequest(any_day=day, **fields))


def cell(day: dt.date, person: str = "chi"):
    row = next(r for r in week(day).rows if r.member_id == person)
    return next(c for c in row.cells if c.date == day)


def steps(item: Task) -> list[TaskStep]:
    return sorted(TaskStepRepository().find_by(task_id=item.id), key=lambda s: s.position)


def pushed_change(item: Task, new: dt.date, when: dt.datetime, by: str = "chi", **fields) -> None:
    """A move stored at a chosen time."""
    old = stored(item)
    TaskRepository().save(old.model_copy(update={"planned_date": new}))
    DateChangeRepository().add(
        DateChange(
            task_id=item.id, kind="Ngày kế hoạch", old_date=old.planned_date, new_date=new, reason="Chờ số kế toán",
            changed_by=by, changed_by_name=f"Người {by}", changed_at=when, batch=when.isoformat(), **fields,
        )
    )  # fmt: skip


def mail(today: dt.date) -> MailBusiness:
    return MailBusiness(BoardBusiness(load_workspace(), None, today))


def lines(kind: str, today: dt.date, person: str) -> list:
    business = mail(today)
    since, until = mail_time(business.previous_mail_day()), mail_time(today)
    return getattr(business, kind)(MemberRepository().get_or_raise(person), since, until)


# ---- group A ----
def test_br50_durations_and_days_as_typed() -> None:
    assert (DURATIONS[0], DURATIONS[7], DURATIONS[8], DURATIONS[-1]) == (0.25, 2, 2.5, 8)
    assert [duration_text(h) for h in (0.5, 1, 1.5, 10 / 3)] == ["30 phút", "1 giờ", "1 giờ 30 phút", "3 giờ 20 phút"]
    today = d(27)
    assert parse_day("5/1", today) == d(5, 1) and parse_day(" 20-12 ", today) == d(20)
    assert parse_day("05/01/2027", today) == parse_day("5.1.27", today) == d(5, 1)
    for wrong in ("35/1", "5", "a/b", "30/2/2027", "5/13"):
        with pytest.raises(ValueError):
            parse_day(wrong, today)


def test_ac104_a_start_needs_a_duration() -> None:
    refused(lambda: add(planned_date=TUE, start_time=at(8, 30)), NO_DURATION)
    assert TaskRepository().count() == 0
    item = add(planned_date=TUE, start_time=at(8, 30), estimated_hours=0.5)
    assert cell(TUE).tasks[0].time_text == "8:30-9:00" and item.estimated_hours == 0.5
    add(planned_date=TUE)


def test_ac105_an_old_task_without_duration_waits_for_the_next_change_of_its_time() -> None:
    old = task("Việc cũ", assignee="chi", planned_date=TUE, due_date=FRI, start_time=at(9))
    update(old, description="Thêm mô tả")
    refused(lambda: update(old, planned_date=WED), NO_DURATION)
    refused(lambda: move(MoveMode.NEXT_DAY, old), NO_DURATION)
    login("chi")
    update(old, planned_date=WED, estimated_hours=1.5)  # nobody gave a duration: who does the task may
    assert (stored(old).planned_date, stored(old).estimated_hours) == (WED, 1.5)
    refused(lambda: update(old, estimated_hours=3), "Bạn không được sửa thông tin này")


def test_br50_the_move_window_gives_the_missing_duration() -> None:
    item = task("Chưa có giờ", assignee="chi", planned_date=TUE, due_date=FRI)
    login("chi")
    fields = {"target_date": TUE, "change_time": True, "target_time": at(10)}
    refused(lambda: move(MoveMode.PICK_DATE, item, **fields), NO_DURATION)
    move(MoveMode.PICK_DATE, item, **fields, target_hours=0.75)
    assert (stored(item).start_time, stored(item).estimated_hours) == (at(10), 0.75)
    move(MoveMode.PICK_DATE, item, **{**fields, "target_time": at(11)}, target_hours=5)
    assert stored(item).estimated_hours == 0.75, "a duration that is there stays"


def test_ac106_a_new_task_comes_with_its_steps_or_not_at_all() -> None:
    three = [
        StepInputDTO(title="Lấy số liệu", planned_date=TUE, start_time=at(8), estimated_hours=5),
        StepInputDTO(title="Phân tích", planned_date=WED, estimated_hours=4),
        StepInputDTO(title="Xác nhận"),
    ]
    item = add(due_date=THU, steps=three)
    assert [(s.title, s.planned_date, s.position) for s in steps(item)] == [
        ("Lấy số liệu", TUE, 1), ("Phân tích", WED, 2), ("Xác nhận", None, 3),
    ]  # fmt: skip
    assert stored(item).planned_date == TUE
    for wrong, message in (
        (StepInputDTO(title="X"), "Mỗi bước phải có tên"),
        (StepInputDTO(title="Thiếu giờ", planned_date=TUE, start_time=at(9)), NO_DURATION),
        (StepInputDTO(title="Sau hạn", planned_date=FRI), "Hãy ghi lý do"),
    ):
        refused(lambda wrong=wrong: add(due_date=THU, steps=[three[2], wrong]), message)
    assert TaskRepository().count() == 1 and TaskStepRepository().count() == 3


def test_ac108_recurring_steps_need_a_duration_too() -> None:
    def save(**fields) -> None:
        values = {"title": "Doanh thu", "assignee_id": "chi", "repeat": RepeatKind.WORKING_DAY, "due_working_day": 4}
        SaveRecurringService(TODAY).handle(SaveRecurringRequest(**values, **fields))

    refused(lambda: save(start_time=at(8)), NO_DURATION)
    refused(lambda: save(steps=[RecurringStepDTO(title="Bước 1", working_day=2, start_time=at(8))]), NO_DURATION)
    save(steps=[RecurringStepDTO(title="Bước 1", working_day=2, start_time=at(8), estimated_hours=1)])


# ---- group B: planned after the deadline ----
def test_ac109_a_task_moved_beyond_its_deadline_is_listed_until_it_fits_again() -> None:
    project("Dự án Z", owner_id="lead", created_by="lead")
    item = task(
        "Doanh thu", assignee="chi", category=TaskCategory.PROJECT, project_id="Dự án Z", planned_date=WED, due_date=THU
    )
    login("chi")
    move(MoveMode.PICK_DATE, item, target_date=FRI, reason="Chờ số kế toán")

    def shown():
        answer = GetProjectsService(TODAY).handle(GetProjectsRequest(project_id="Dự án Z", team_view=True))
        return answer.projects[0].risk_count, answer.risks

    count, (risk,) = shown()
    assert count == 1
    assert (risk.title, risk.due_date, risk.new_date) == ("Doanh thu", THU, FRI)
    assert (risk.moved_by, risk.reason, risk.people_names) == ("Người chi", "Chờ số kế toán", "Người chi")
    team = ListMyTasksService(TODAY).handle(ListMyTasksRequest(team_view=True))
    assert [r.task_id for r in team.risks] == [item.id]
    login(None)
    assert GetProjectsService(FRI).handle(GetProjectsRequest()).projects[0].risk_count == 0, "late now, not a risk"
    update(item, due_date=FRI)
    assert shown() == (0, [])


def test_ac109_a_step_beyond_the_deadline_keeps_its_reason() -> None:
    item = task("Báo cáo", assignee="chi", planned_date=WED, due_date=THU)
    login("chi")
    update(item, steps=[StepInputDTO(title="Gửi", planned_date=FRI)], reason="Kế toán nghỉ")
    (risk,) = ListMyTasksService(TODAY).handle(ListMyTasksRequest(team_view=True)).risks
    assert (risk.title, risk.new_date, risk.reason, risk.moved_by) == ("Báo cáo: Gửi", FRI, "Kế toán nghỉ", "Người chi")
    assert GetTaskService(TODAY).handle(GetTaskRequest(task_id=item.id)).task.move_count == 0
    refused(lambda: UndoLastMoveService(TODAY).handle(EmptyRequest()), "Không có lần dời nào để hoàn tác")


def test_ac110_the_person_in_charge_is_told_once() -> None:
    project("Dự án Z", owner_id="lead")
    item = task(
        "Doanh thu", assignee="chi", category=TaskCategory.PROJECT, project_id="Dự án Z", planned_date=WED, due_date=THU
    )
    pushed_change(item, FRI, dt.datetime.combine(TUE, at(15), tzinfo=mail_time(TUE).tzinfo))
    (line,) = lines("pushed_for", WED, "lead")
    assert (line.title, line.project_name, line.new_date, line.reason) == (
        "Doanh thu",
        "Dự án Z",
        FRI,
        "Chờ số kế toán",
    )
    assert [lines("pushed_for", WED, p) for p in ("chi", "sep", "an")] == [[], [], []]
    assert lines("pushed_for", THU, "lead") == [], "said yesterday"


def test_ac111_without_a_project_every_lead_is_told_except_who_moved_it() -> None:
    first = task("Phát sinh", assignee="chi", planned_date=WED, due_date=THU)
    project("Chưa ai phụ trách")
    second = task(
        "Việc dự án", assignee="chi", category=TaskCategory.PROJECT, project_id="Chưa ai phụ trách", due_date=THU
    )
    third = task("Kịp xong", assignee="chi", planned_date=WED, due_date=THU)
    when = dt.datetime.combine(TUE, at(16), tzinfo=mail_time(TUE).tzinfo)
    pushed_change(first, FRI, when)
    pushed_change(second, FRI, when, by="lead")
    pushed_change(third, FRI, when)
    TaskRepository().save(stored(third).model_copy(update={"status": TaskStatus.DONE, "completed_date": TUE}))
    assert {x.title for x in lines("pushed_for", WED, "sep")} == {"Phát sinh", "Việc dự án"}
    assert [x.title for x in lines("pushed_for", WED, "lead")] == ["Phát sinh"]


class Box:
    def __init__(self) -> None:
        self.sent = []

    def send(self, message, **_) -> None:
        self.sent.append(message)


def test_uc18_the_new_parts_are_in_the_mail_and_send_one_by_themselves() -> None:
    item = task("Phát sinh", assignee="chi", planned_date=FRI, due_date=d(12, 1))
    pushed_change(item, d(13, 1), dt.datetime.combine(TUE, at(15), tzinfo=mail_time(TUE).tzinfo))
    box = Box()
    SendMorningMailService(WED, box).handle(EmptyRequest())
    assert sorted(m.to[0] for m in box.sent) == ["lead@congty.vn", "sep@congty.vn"], "nothing today, only the news"
    text = box.sent[0].content.to_text()
    assert "VIỆC BỊ DỜI QUÁ HẠN (1)" in text and "Chờ số kế toán" in text
    assert "VIỆC MỚI ĐƯỢC GIAO" not in text and "VIỆC ĐANG TRÙNG GIỜ" not in text


# ---- group B: overtime ----
def test_ac112_overtime_raises_the_hours_of_that_day_only() -> None:
    login("chi")
    extra(TUE, 17, 2)
    login(None)
    for day in (TUE, WED):
        task("Việc dài", assignee="chi", planned_date=day, due_date=FRI, estimated_hours=9.5)
    assert (cell(TUE).limit_hours, cell(TUE).overtime_hours, cell(TUE).overloaded) == (10, 2, False)
    assert (cell(WED).limit_hours, cell(WED).overtime_hours, cell(WED).overloaded) == (8, 0, True)
    task("Thêm", assignee="chi", planned_date=TUE, due_date=FRI, estimated_hours=1)
    assert cell(TUE).overloaded
    people = ListMyTasksService(TUE).handle(ListMyTasksRequest(whole_team=True)).people
    assert next(p for p in people if p.member_id == "chi").limit_hours == 10


def test_ac113_who_may_declare_which_hours() -> None:
    login("chi")
    refused(lambda: extra(TUE, 16, 2), "Tăng ca ngày thường phải nằm ngoài 8:00-17:00.")
    refused(lambda: extra(TUE, 6, 3), "Tăng ca ngày thường phải nằm ngoài 8:00-17:00.")
    refused(lambda: extra(TUE, 17, 2, member_id="an"), "Bạn chỉ khai được tăng ca cho mình.")
    refused(lambda: extra(TUE, 20, 5), "kéo sang ngày hôm sau")
    refused(lambda: extra(None, 17, 2), "Hãy chọn ngày")
    refused(lambda: extra(TUE, 17, None), "Hãy chọn thời lượng tăng ca")
    extra(TUE, 6, 2)
    refused(lambda: extra(TUE, 17, 2), "đã khai tăng ca. Hãy sửa dòng đã có.")
    (mine,) = OvertimeRepository().list_all()
    extra(TUE, 17, 1.5, id=mine.id, note="Doanh thu")
    (mine,) = OvertimeRepository().list_all()
    assert (mine.member_id, mine.start_time, mine.hours, mine.note) == ("chi", at(17), 1.5, "Doanh thu")
    login("an")
    refused(lambda: drop(mine.id), "Bạn chỉ khai được tăng ca cho mình.")
    refused(lambda: extra(TUE, 18, 1, id=mine.id), "Bạn chỉ khai được tăng ca cho mình.")
    seen = week(TUE, overtime_month=TUE).overtime
    assert [(o.full_name, o.time_text, o.can_edit) for o in seen] == [("Người chi", "17:00-18:30", False)]
    login("lead")
    extra(WED, 17, 1, member_id="an")
    drop(mine.id)
    assert [o.member_id for o in OvertimeRepository().list_all()] == ["an"]


def test_uc21_overtime_and_holidays_never_touch_each_other() -> None:
    extra(TUE, 17, 2, member_id="chi")
    assert HolidayRepository().count() == 1
    rows = [HolidayInputDTO(date=d(6, 2), name="Tết")]
    SaveHolidaysService(TODAY).handle(SaveHolidaysRequest(rows=rows))
    assert OvertimeRepository().count() == 1 and [h.name for h in HolidayRepository().list_all()] == ["Tết"]
    login("chi")
    refused(lambda: SaveHolidaysService(TODAY).handle(SaveHolidaysRequest(rows=rows)), "Chỉ sếp hoặc trưởng team")


def test_ac114_a_saturday_opens_with_overtime() -> None:
    refused(lambda: add(planned_date=SAT), "Ngày 09/01/2027 không phải ngày làm việc. Hãy chọn ngày khác.")
    assert len(week(SAT).days) == 5
    login("chi")
    extra(SAT, 8, 4)
    item = add(planned_date=SAT, start_time=at(8), estimated_hours=3)
    shown = week(SAT)
    assert [day.label for day in shown.days][-1] == "Thứ 7" and shown.friday == FRI
    assert (cell(SAT).hours, cell(SAT).limit_hours, cell(SAT).overloaded) == (3, 4, False)
    month = GetWeekService(TODAY).handle(GetWeekRequest(month=SAT)).month
    assert {len(days) for days in month.weeks} == {6}
    assert len(week(d(19, 1)).days) == 5
    move(MoveMode.NEXT_DAY, item)
    assert stored(item).planned_date == d(11, 1), "the quick buttons keep to working days"
    move(MoveMode.PICK_DATE, item, target_date=SAT)
    login("an")
    assert len(week(SAT).days) == 5, "a member sees their own week"


def test_ac115_everybody_of_the_task_and_no_overtime_taken_from_under_it() -> None:
    project("Dự án Z")
    extra(SAT, 8, 4, member_id="chi")
    team = {"category": TaskCategory.PROJECT, "project_id": "Dự án Z", "co_worker_ids": ["an"]}
    refused(lambda: add(planned_date=SAT, **team), "Người an chưa khai tăng ca ngày này.")
    item = add(planned_date=SAT, category=TaskCategory.PROJECT, project_id="Dự án Z")
    refused(lambda: update(item, assignee_id="an"), "không phải ngày làm việc")
    refused(lambda: update(item, co_worker_ids=["an"]), "Người an chưa khai tăng ca")
    (hers,) = OvertimeRepository().list_all()
    refused(lambda: drop(hers.id), "Ngày 09/01/2027 còn 1 việc. Hãy dời việc sang ngày khác trước.")
    refused(lambda: extra(d(10, 1), 8, 4, id=hers.id), "còn 1 việc")
    extra(SAT, 9, 2, id=hers.id)
    extra(SAT, 8, 4, member_id="an")
    update(item, co_worker_ids=["an"])
    move(MoveMode.PICK_DATE, item, target_date=FRI)
    drop(hers.id)
    step = [StepInputDTO(title="Bước an", assignee_id="an", planned_date=SAT)]
    update(item, steps=step)
    refused(lambda: update(item, steps=[StepInputDTO(title="Cả nhóm", planned_date=SAT)]), "Người chi chưa khai")


def test_ac116_the_overview_adds_up_overtime_and_the_file_stays() -> None:
    task("Việc", assignee="chi", planned_date=TUE, due_date=FRI)
    extra(TUE, 17, 2, member_id="chi")
    extra(SAT, 8, 4, member_id="chi")
    extra(d(6, 2), 8, 3, member_id="chi")
    period = {"date_from": d(1, 1), "date_to": d(31, 1)}
    answer = GetOverviewService(TODAY).handle(OverviewRequest(**period))
    hours = {m.full_name: m.overtime_hours for m in answer.members}
    assert (hours["Người chi"], hours["Người an"], hours["Cả team"]) == (6, 0, 6)
    book = load_workbook(BytesIO(ExportOverviewService(TODAY).handle(OverviewRequest(**period)).content))
    assert "Giờ tăng ca" not in [c.value for c in book["Tong hop"][1]]


def test_ac117_new_tasks_and_overlaps_are_in_the_morning_mail() -> None:
    login("lead")
    item = add(TUE, title="Được giao", assignee_id="an", planned_date=THU)
    login("an")
    add(TUE, title="Tự thêm", assignee_id="an", planned_date=THU)
    login(None)
    late = dt.datetime.combine(TUE, at(16), tzinfo=mail_time(TUE).tzinfo)
    line = stored(item).given[0].model_copy(update={"at": late})
    TaskRepository().save(stored(item).model_copy(update={"given": [line]}))
    assert [(g.title, g.by_name) for g in lines("given_to", WED, "an")] == [("Được giao", "Người lead")]
    assert lines("given_to", THU, "an") == [] and lines("given_to", WED, "chi") == []
    for name, hour in (("Họp", 9), ("Báo cáo", 9), ("Riêng", 14)):
        task(name, assignee="an", planned_date=FRI, due_date=FRI, start_time=at(hour), estimated_hours=1)
    an = MemberRepository().get_or_raise("an")
    assert {v.title for v in mail(WED).clashes_of(an)} == {"Họp", "Báo cáo"}
    assert mail(d(30)).clashes_of(an) == [], "more than a week away"


def test_br55_only_what_somebody_else_gives_counts() -> None:
    project("Dự án Z", created_by="lead")
    login("an")
    mine = add(assignee_id="an", planned_date=TUE)
    assert stored(mine).given == []
    login("lead")
    update(mine, category=TaskCategory.PROJECT, project_id="Dự án Z", co_worker_ids=["chi"])
    assert [g.member_id for g in stored(mine).given] == ["chi"]
    update(mine, assignee_id="binh")
    assert [g.member_id for g in stored(mine).given] == ["chi", "binh"]
    update(mine, co_worker_ids=[])
    assert [(g.member_id, g.by_name) for g in stored(mine).given] == [("binh", "Người lead")]


def test_ac118_without_overtime_everything_is_as_before() -> None:
    old = Task.model_validate(
        {
            "title": "Việc cũ", "category": "Phát sinh", "assignee_id": "chi", "planned_date": "2027-01-01",
            "due_date": "2027-01-08", "estimated_hours": "3",
        }
    )  # fmt: skip
    TaskRepository().add(old)  # planned before the day became a holiday
    shown = cell(d(1, 1))
    assert (shown.hours, shown.limit_hours, shown.overloaded, len(week(d(1, 1)).days)) == (3, 8, False, 5)
    update(old, assignee_id="an")
    assert stored(old).assignee_id == "an", "an old task on a holiday can still be handed over"
    move(MoveMode.NEXT_DAY, old)
    assert stored(old).planned_date == d(4, 1) and len(history(old)) == 1
    request = MoveTasksRequest(mode=MoveMode.NEXT_WEEK, task_ids=[old.id], reason="Để tuần sau")
    MoveTasksService(TODAY).handle(request)
    assert ProjectRepository().count() == 0 and stored(old).planned_date == d(11, 1)
