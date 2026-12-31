"""UC-04 .. UC-09: profile, own data only, overview, export."""

from datetime import timedelta
from io import BytesIO

import pytest
from openpyxl import load_workbook

from backend.core.access import User, UserRepository
from backend.core.base import EmptyRequest
from backend.core.current_user import CurrentUser, set_current_user
from backend.core.exceptions import BusinessRuleViolation, ConflictError, PermissionDeniedError
from backend.features.attendance.dto.export_dto import ExportOverviewRequest
from backend.features.attendance.dto.import_dto import ImportFilesRequest
from backend.features.attendance.dto.overview_dto import OverviewRequest
from backend.features.attendance.dto.profile_dto import SaveMyProfileRequest
from backend.features.attendance.dto.timesheet_dto import MyTimesheetRequest
from backend.features.attendance.services.commit_import_service import CommitImportService
from backend.features.attendance.services.export_overview_service import ExportOverviewService
from backend.features.attendance.services.get_my_profile_service import GetMyProfileService
from backend.features.attendance.services.get_my_timesheet_service import GetMyTimesheetService
from backend.features.attendance.services.get_overview_service import GetOverviewService
from backend.features.attendance.services.save_my_profile_service import SaveMyProfileService
from backend.features.attendance.tests.files import FIRST, punch_file, summary_file

FULL = "9,X_HC"


@pytest.fixture
def data():
    punches = [("00001", FIRST + timedelta(days=n), "07:50:00", "17:05:00", 9) for n in range(5)]
    punches += [("00002", FIRST, "07:40:00", None, 0)]
    summary = summary_file({"00001": [[FULL] * 5], "00002": [["", "8,F", FULL, FULL, FULL]]})
    CommitImportService().handle(ImportFilesRequest(files=[punch_file(punches), summary]))


@pytest.fixture
def login():
    def become(username: str, full_name: str = "Lê Thị Thử") -> None:
        if UserRepository().by_username(username) is None:
            UserRepository().add(User(username=username, full_name=full_name))
        set_current_user(CurrentUser(username, full_name))

    yield become
    set_current_user(None)


def link(code: str, *, accept_unknown: bool = False):
    request = SaveMyProfileRequest(employee_code=code, email="Thu@Congty.vn", accept_unknown=accept_unknown)
    return SaveMyProfileService().handle(request)


def test_profile_is_asked_once(data, login) -> None:
    login("thu")
    assert not GetMyProfileService().handle(EmptyRequest()).complete
    saved = link("1")
    assert (saved.saved, saved.employee_code, saved.email, saved.team) == (True, "00001", "thu@congty.vn", "Phòng Thử › Nhóm A")  # fmt: skip
    assert GetMyProfileService().handle(EmptyRequest()).complete
    with pytest.raises(PermissionDeniedError):
        link("2")


def test_an_unknown_code_is_confirmed_first(data, login) -> None:
    login("thu")
    assert not link("99999").saved
    assert not GetMyProfileService().handle(EmptyRequest()).complete
    assert link("99999", accept_unknown=True).saved


def test_nobody_takes_the_code_of_somebody_else(data, login) -> None:
    login("khac", "Trần Văn Khác")
    with pytest.raises(BusinessRuleViolation):
        link("1")
    with pytest.raises(BusinessRuleViolation):
        link("1", accept_unknown=True)
    login("thu")
    link("1")
    login("thu2")
    with pytest.raises(ConflictError):
        link("1")


def test_a_code_taken_before_the_data_exists_is_checked_later(login) -> None:
    login("khac", "Trần Văn Khác")
    assert link("1", accept_unknown=True).saved
    CommitImportService().handle(ImportFilesRequest(files=[summary_file({"00001": [[FULL] * 5]})]))
    with pytest.raises(BusinessRuleViolation):
        GetMyTimesheetService().handle(MyTimesheetRequest())


def test_my_timesheet_is_mine(data, login) -> None:
    assert GetMyTimesheetService().handle(MyTimesheetRequest()).person is None, "nobody logged in"
    login("thu")
    assert GetMyTimesheetService().handle(MyTimesheetRequest()).person is None, "no profile yet"
    link("2")
    found = GetMyTimesheetService().handle(MyTimesheetRequest())
    view = found.person
    assert view.employee_code == "00002"
    assert view.headline == "Còn 1 ngày cần xác nhận với HR"
    assert (view.days[0].label, view.days[0].time_in, view.days[0].time_out) == ("Thiếu vân tay", "07:40", "--:--")
    assert found.updated_at == GetOverviewService().handle(OverviewRequest()).updated_at is not None, "one date for all"


def test_overview_filters_by_unit(data) -> None:
    everybody = GetOverviewService().handle(OverviewRequest())
    assert [p.employee_code for p in everybody.people] == ["00002", "00001"], "people with open days first"
    assert [t.label for t in everybody.teams] == ["Phòng Thử", "Phòng Thử › Nhóm A"]
    assert (everybody.daily[0].missing_punch, sum(a.count for a in everybody.arrivals)) == (1, 5)
    unit = GetOverviewService().handle(OverviewRequest(team=everybody.teams[0].key))
    assert len(unit.people) == 2
    assert GetOverviewService().handle(OverviewRequest(team="Khối Thử › Phòng")).people == []


def test_overview_without_data() -> None:
    assert GetOverviewService().handle(OverviewRequest()).period is None


def test_export(data) -> None:
    file = ExportOverviewService().handle(ExportOverviewRequest(period_key="2026-12"))
    book = load_workbook(BytesIO(file.content))
    assert book.sheetnames == ["Tổng hợp", "Chi tiết từng ngày"]
    assert book["Tổng hợp"].max_row == 3
    assert book["Chi tiết từng ngày"].max_row == 11, "days no file covers are left out"
