"""Passing and failing cases of each rule, with the exact message of section 7."""

import datetime as dt
from decimal import Decimal

import pytest

from backend.core.current_user import CurrentUser
from backend.core.exceptions import BusinessRuleViolation
from backend.features.so_tasks.business.access_business import (
    AccessBusiness,
    CancelTaskRule,
    EditTaskRule,
    LinkAccessRule,
    ManagerRule,
    ViewTaskRule,
)
from backend.features.so_tasks.business.calendar_business import CalendarBusiness
from backend.features.so_tasks.business.link_business import LinkBusiness, LinkRule
from backend.features.so_tasks.business.move_business import UndoRule
from backend.features.so_tasks.business.project_business import ProjectRule
from backend.features.so_tasks.business.recurring_business import DueDayRule
from backend.features.so_tasks.business.settings_business import HolidayRule, MemberLeaveRule, MemberRule
from backend.features.so_tasks.business.task_business import TaskBusiness
from backend.features.so_tasks.business.task_rules import (
    AssignmentRule,
    CategoryRule,
    DueAfterPlanRule,
    HoursRule,
    MovableRule,
    ReasonRule,
    TitleRule,
    WorkingDayRule,
    to_hours,
)
from backend.features.so_tasks.exceptions import ReasonRequiredError
from backend.features.so_tasks.models.checks import (
    Assignment,
    CategoryChoice,
    DateSpan,
    HolidayCheck,
    LeaveCheck,
    LinkAccess,
    LinkCheck,
    MemberCheck,
    ProjectCheck,
    StatusChange,
    TaskAccess,
    UndoCheck,
    Viewer,
)
from backend.features.so_tasks.models.entities import DateChange, Member, Project, Task, TaskLink
from backend.features.so_tasks.models.enums import (
    DateKind,
    MoveMode,
    ProjectStatus,
    TaskCategory,
    TaskGroup,
    TaskStatus,
)
from backend.features.so_tasks.tests.helpers import TODAY, d, user

MANAGER = Viewer(username="lead", is_manager=True, member_id="lead")
AN = Viewer(username="an", member_id="an")
OUTSIDER = Viewer(username="la")


def make(**fields) -> Task:
    values = {"title": "Việc A", "category": TaskCategory.AD_HOC, "assignee_id": "an", "created_by": "lead"}
    return Task(**{**values, "planned_date": TODAY, "due_date": TODAY, **fields})


def person(name: str = "an", **fields) -> Member:
    return Member(id=name, username=name, full_name=name, **fields)


def running(status: ProjectStatus = ProjectStatus.ACTIVE) -> Project:
    return Project(id="x", name="Dự án X", start_date=TODAY, end_date=TODAY, status=status)


NOW = dt.datetime(2026, 12, 24, 8, tzinfo=dt.UTC)
CHANGE = DateChange(
    id="c", task_id="t", kind=DateKind.PLANNED, old_date=d(24), new_date=d(25), batch="b", changed_at=NOW
)
MOVED = make(id="t", planned_date=d(25))
LEAD_LINK = TaskLink(task_id="t", name="F", address="D:\\", added_by="lead", added_at=NOW)
SPAN = {"start_date": d(1), "end_date": d(2)}
OK_MEMBER = {"username": "an", "full_name": "An"}

CASES = [
    (TitleRule(), ["abc", "x" * 200], ["", "ab", "x" * 201],
     "Tên việc phải có từ 3 đến 200 ký tự (việc định kỳ tối đa 180 ký tự)."),
    (TitleRule(180), ["x" * 180], ["x" * 181],
     "Tên việc phải có từ 3 đến 200 ký tự (việc định kỳ tối đa 180 ký tự)."),
    (CategoryRule(),
     [CategoryChoice(category=TaskCategory.AD_HOC), CategoryChoice(category=TaskCategory.PROJECT, project=running())],
     [CategoryChoice(category=TaskCategory.PROJECT),
      CategoryChoice(category=TaskCategory.PROJECT, project=running(ProjectStatus.DONE))],
     "Hãy chọn dự án đang làm cho việc loại Dự án."),
    (AssignmentRule(), [Assignment(viewer=AN, assignee=person())],
     [Assignment(viewer=AN, assignee=person("binh")), Assignment(viewer=AN, assignee=person(), foreign_project=True)],
     "Bạn chỉ được thêm việc cho mình, trong dự án mình tham gia."),
    (ManagerRule(), [MANAGER], [AN, OUTSIDER], "Chỉ sếp hoặc trưởng team được làm việc này."),
    (WorkingDayRule(), [TODAY, d(25)], [d(26)],
     "Ngày 26/12/2026 không phải ngày làm việc. Hãy chọn ngày khác."),
    (WorkingDayRule([d(1, 1)]), [d(4, 1)], [d(1, 1)],
     "Ngày 01/01/2027 không phải ngày làm việc. Hãy chọn ngày khác."),
    (DueAfterPlanRule(), [DateSpan(planned_date=d(24), due_date=d(24))], [DateSpan(planned_date=d(25), due_date=d(24))],
     "Deadline phải bằng hoặc sau ngày kế hoạch."),
    (ViewTaskRule(),
     [TaskAccess(viewer=AN, task=make()), TaskAccess(viewer=MANAGER, task=make(assignee_id="chi")),
      TaskAccess(viewer=AN, task=make(assignee_id="chi", project_id="x"), joined_projects=frozenset({"x"}))],
     [TaskAccess(viewer=AN, task=make(assignee_id="chi")), TaskAccess(viewer=OUTSIDER, task=make()),
      TaskAccess(viewer=AN, task=make(assignee_id="chi", project_id="y"), joined_projects=frozenset({"x"}))],
     "Bạn không có quyền xem việc này."),
    (EditTaskRule(),
     [TaskAccess(viewer=AN, task=make(), fields=frozenset({"planned_date", "status", "waiting_for"})),
      TaskAccess(viewer=AN, task=make(created_by="an"), fields=frozenset({"title", "due_date", "category"})),
      TaskAccess(viewer=MANAGER, task=make(), fields=frozenset({"assignee_id"}))],
     [TaskAccess(viewer=AN, task=make(), fields=frozenset({"due_date"})),
      TaskAccess(viewer=AN, task=make(created_by="an"), fields=frozenset({"assignee_id"})),
      TaskAccess(viewer=AN, task=make(created_by="an", category=TaskCategory.RECURRING), fields=frozenset({"title"})),
      TaskAccess(viewer=AN, task=make(assignee_id="chi"), fields=frozenset({"status"}))],
     "Bạn không được sửa thông tin này. Hãy nhờ sếp hoặc trưởng team."),
    (CancelTaskRule(),
     [StatusChange(viewer=AN, task=make(), status=TaskStatus.DONE),
      StatusChange(viewer=AN, task=make(created_by="an"), status=TaskStatus.CANCELLED),
      StatusChange(viewer=MANAGER, task=make(), status=TaskStatus.CANCELLED)],
     [StatusChange(viewer=AN, task=make(), status=TaskStatus.CANCELLED),
      StatusChange(viewer=AN, task=make(status=TaskStatus.CANCELLED), status=TaskStatus.TODO)],
     "Việc được giao chỉ sếp hoặc trưởng team được hủy hoặc mở lại sau khi hủy."),
    (ReasonRule(),
     [DateSpan(planned_date=d(25), due_date=d(25)), DateSpan(planned_date=d(28), due_date=d(25), reason="Chờ")],
     [DateSpan(planned_date=d(28), due_date=d(25)), DateSpan(planned_date=d(28), due_date=d(25), reason="ab"),
      DateSpan(planned_date=d(28), due_date=d(25), reason="x" * 501)],
     "Ngày mới nằm sau deadline. Hãy ghi lý do (từ 3 đến 500 ký tự)."),
    (MovableRule(), [make(), make(status=TaskStatus.WAITING)],
     [make(status=TaskStatus.DONE), make(status=TaskStatus.CANCELLED)],
     "Việc 'Việc A' đã xong hoặc đã hủy nên không dời ngày được."),
    (UndoRule(), [UndoCheck(changes=[CHANGE], tasks={"t": MOVED}, latest={"t": "c"})],
     [UndoCheck(changes=[], tasks={}, latest={}),
      UndoCheck(changes=[CHANGE], tasks={"t": MOVED}, latest={"t": "later"}),
      UndoCheck(changes=[CHANGE], tasks={"t": make(id="t", planned_date=d(30))}, latest={"t": "c"})],
     "Không có lần dời nào để hoàn tác, hoặc ngày của việc đã được đổi tiếp."),
    (ProjectRule(), [ProjectCheck(name="abc", **SPAN), ProjectCheck(name="abc", closing=True, **SPAN)],
     [ProjectCheck(name="ab", **SPAN), ProjectCheck(name="x" * 201, **SPAN), ProjectCheck(name="abc"),
      ProjectCheck(name="abc", name_taken=True, **SPAN), ProjectCheck(name="abc", start_date=d(2), end_date=d(1)),
      ProjectCheck(name="abc", closing=True, open_tasks=1, **SPAN)],
     "Tên dự án phải có từ 3 đến 200 ký tự và không trùng; ngày kết thúc không trước ngày bắt đầu; "
     "dự án còn việc đang mở thì chưa đóng được."),
    (DueDayRule(), [1, 31], [0, 32, None], "Ngày hạn hằng tháng phải từ 1 đến 31."),
    (HoursRule(), [None, Decimal("0.01"), Decimal(200)], [Decimal(0), Decimal(-1), Decimal("200.01")],
     "Số giờ dự kiến phải lớn hơn 0 và không quá 200."),
    (MemberRule(), [MemberCheck(**OK_MEMBER), MemberCheck(**OK_MEMBER, email="a.b@congty.com.vn", sort_order=999)],
     [MemberCheck(full_name="An"), MemberCheck(username="an"), MemberCheck(**OK_MEMBER, username_taken=True),
      MemberCheck(**OK_MEMBER, email="abc"), MemberCheck(**OK_MEMBER, email="a@b@c.vn"),
      MemberCheck(**OK_MEMBER, sort_order=0), MemberCheck(**OK_MEMBER, sort_order=1000)],
     "Tên đăng nhập và họ tên bắt buộc, tên đăng nhập không trùng, email đúng dạng, thứ tự từ 1 đến 999."),
    (MemberLeaveRule(),
     [LeaveCheck(full_name="An", leaving=True), LeaveCheck(full_name="An", leaving=False, open_items=2)],
     [LeaveCheck(full_name="An", leaving=True, open_items=2)],
     "An còn 2 việc đang mở hoặc việc định kỳ. Hãy giao lại cho người khác trước."),
    (HolidayRule(), [HolidayCheck(day=TODAY, name="Tết")],
     [HolidayCheck(name="Tết"), HolidayCheck(day=TODAY), HolidayCheck(day=TODAY, name="x" * 101),
      HolidayCheck(day=TODAY, name="Tết", repeated=True)],
     "Ngày nghỉ phải có ngày và tên, và không được trùng ngày."),
    (LinkRule(),
     [LinkCheck(name="File", address=a) for a in ("http://a", "HTTPS://a.vn/x y", "D:\\SO", "d:\\", "\\\\server\\so")],
     [LinkCheck(address="https://a"), LinkCheck(name="x" * 101, address="https://a"),
      LinkCheck(name="File", address="https://a" + "x" * 2000), LinkCheck(name="File", address="https://a", existing=20),
      *[LinkCheck(name="File", address=a) for a in ("", "abc", "https://", "javascript:alert(1)", "D:", "http://a\nb")]],
     "Hãy nhập tên (tối đa 100 ký tự) và địa chỉ bắt đầu bằng http://, https://, ổ đĩa (ví dụ D:\\) hoặc \\\\. "
     "Mỗi việc tối đa 20 đường dẫn."),
    (LinkAccessRule(),
     [LinkAccess(viewer=AN, task=make()), LinkAccess(viewer=AN, task=make(assignee_id="chi", created_by="an")),
      LinkAccess(viewer=MANAGER, link=LEAD_LINK)],
     [LinkAccess(viewer=AN, task=make(assignee_id="chi")), LinkAccess(viewer=AN, link=LEAD_LINK)],
     "Bạn không được thêm hoặc gỡ đường dẫn này."),
]  # fmt: skip


@pytest.mark.parametrize(("rule", "good", "bad", "message"), CASES, ids=[c[0].code for c in CASES])
def test_rule(rule, good, bad, message) -> None:
    for target in good:
        assert rule.evaluate(target) is None, target
    for target in bad:
        violation = rule.evaluate(target)
        assert violation is not None, target
        assert (violation.rule_code, violation.message) == (rule.code, message)


def test_br02_the_recurring_category_is_never_chosen_nor_left() -> None:
    rule = CategoryRule()
    recurring, ad_hoc = TaskCategory.RECURRING, TaskCategory.AD_HOC
    assert rule.is_satisfied_by(CategoryChoice(category=recurring, previous=recurring))
    for choice in (
        CategoryChoice(category=recurring),
        CategoryChoice(category=recurring, previous=ad_hoc),
        CategoryChoice(category=ad_hoc, previous=recurring),
    ):
        assert "Định kỳ" in rule.evaluate(choice).message


def test_br03_a_manager_gives_work_to_active_members_only() -> None:
    rule = AssignmentRule()
    assert rule.is_satisfied_by(Assignment(viewer=MANAGER, assignee=person("chi"), foreign_project=True))
    for assignee in (None, person("chi", is_active=False)):
        assert "thành viên đang làm" in rule.evaluate(Assignment(viewer=MANAGER, assignee=assignee)).message


def test_br04_who_is_a_manager() -> None:
    members, access = [person("an"), person("lead"), person("chi", is_active=False)], AccessBusiness()
    member, lead = access.viewer(user("an"), members), access.viewer(user("lead"), members)
    assert (member.member_id, member.is_manager) == ("an", False), "matched without case and spaces"
    assert (lead.member_id, lead.is_manager) == ("lead", True)
    admin = access.viewer(CurrentUser("u-admin", is_admin=True), members)
    assert admin.is_manager and admin.member_id is None
    assert access.viewer(CurrentUser("u-master", is_master=True), members).is_manager
    assert access.viewer(None, members).is_manager, "system code (scheduled runs)"
    assert access.viewer(user("chi"), members).member_id is None, "left the team"


def test_br12_steps_skip_weekends_and_holidays() -> None:
    calendar = CalendarBusiness([d(1, 1), d(28)])
    assert calendar.step(MoveMode.NEXT_DAY, d(25)) == d(29), "weekend, then a holiday"
    assert calendar.step(MoveMode.PREVIOUS_DAY, d(29)) == d(25)
    assert calendar.step(MoveMode.PREVIOUS_DAY, d(4, 1)) == d(31), "holiday 01/01, back over the year"
    assert calendar.step(MoveMode.NEXT_WEEK, d(22)) == d(29)
    assert calendar.step(MoveMode.NEXT_WEEK, d(25)) == d(4, 1)


def test_br13_raises_the_error_the_page_recognises() -> None:
    with pytest.raises(ReasonRequiredError) as caught:
        ReasonRule().check(DateSpan(planned_date=d(28), due_date=d(25)))
    assert caught.value.code == "REASON_REQUIRED" and isinstance(caught.value, BusinessRuleViolation)


def test_br10_br11_late_and_groups_at_their_edges() -> None:
    day = TaskBusiness(TODAY)
    late = make(due_date=d(23), planned_date=d(30))
    assert day.is_late(late) and day.days_late(late) == 1 and day.group(late) == TaskGroup.LATE
    assert not day.is_late(make(due_date=TODAY)) and not day.is_late(make(due_date=d(1), status=TaskStatus.DONE))
    assert day.group(make(planned_date=d(25), due_date=TODAY)) == TaskGroup.TODAY, "due today"
    assert day.group(make(planned_date=d(1), due_date=d(31))) == TaskGroup.TODAY, "planned earlier, not finished"
    assert day.group(make(planned_date=d(27), due_date=d(31))) == TaskGroup.WEEK, "up to Sunday"
    assert day.group(make(planned_date=d(28), due_date=d(31))) == TaskGroup.LATER
    assert day.group(make(due_date=d(1), status=TaskStatus.CANCELLED)) == TaskGroup.DONE


def test_br22_hours_have_two_decimals() -> None:
    assert to_hours(2.555) == Decimal("2.56") and to_hours(None) is None and to_hours(float("nan")) is None
    assert not HoursRule().is_satisfied_by(to_hours(float("inf")))
    assert not HoursRule().is_satisfied_by(to_hours(0.001))


def test_br28_only_web_addresses_open() -> None:
    assert LinkBusiness().is_web("https://a.vn") and not LinkBusiness().is_web("D:\\SO")
