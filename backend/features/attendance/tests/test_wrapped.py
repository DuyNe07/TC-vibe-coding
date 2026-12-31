"""UC-10, UC-11: the Wrapped of the logged-in user (BR-11 .. BR-13)."""

from datetime import date, timedelta

import pytest

from backend.core import db
from backend.core.access import User, UserRepository
from backend.core.base import EmptyRequest
from backend.core.current_user import CurrentUser, set_current_user
from backend.core.exceptions import NotFoundError
from backend.features.attendance.dto.import_dto import ImportFilesRequest
from backend.features.attendance.dto.profile_dto import SaveMyProfileRequest
from backend.features.attendance.repositories.wrapped_repository import WrappedRepository
from backend.features.attendance.services.commit_import_service import CommitImportService
from backend.features.attendance.services.create_my_wrapped_service import CreateMyWrappedService
from backend.features.attendance.services.get_my_wrapped_service import GetMyWrappedService
from backend.features.attendance.services.save_my_profile_service import SaveMyProfileService
from backend.features.attendance.tests.files import punch_file, summary_file

FIRST = date(2026, 10, 16)  # a Friday, first day of a pay period
LENGTH = 31
DAYS = [FIRST + timedelta(days=n) for n in range(LENGTH)]
WORKDAYS = [d for d in DAYS if d.weekday() < 5]
LEAVE = {date(2026, 11, 2), date(2026, 11, 3)}
FULL, HOLIDAY = "9,X_HC", date(2026, 11, 11)


def load(*, late: str = "07:50:00") -> None:
    """00001 comes at 07:50 (once 07:59:48, once 06:10), 00002 the same minutes, 00003 and 00004 earlier."""

    def at(code: str, day: date) -> tuple[str, str]:
        if code == "00001" and day == WORKDAYS[2]:
            return "07:59:48", "17:05:00"
        if code == "00001" and day == WORKDAYS[3]:
            return "06:10:00", "21:30:00"
        return {"00001": (late, "17:05:00"), "00002": ("07:50:00", "17:05:00")}.get(code, ("07:30:00", "17:40:00"))

    def away(code: str, day: date) -> bool:
        return day == HOLIDAY or (code == "00001" and day in LEAVE)

    codes = ["00001", "00002", "00003", "00004"]
    punches = [(c, d, *at(c, d), 9) for c in codes for d in WORKDAYS if not away(c, d)]

    def cell(code: str, day: date) -> str:
        if day.weekday() >= 5:
            return ""
        return "8,L" if day == HOLIDAY else "8,F" if away(code, day) else f"{FULL};2,OT15" if code == "00003" else FULL

    summary = summary_file({c: [[cell(c, d) for d in DAYS]] for c in codes}, first=FIRST, length=LENGTH)
    CommitImportService().handle(ImportFilesRequest(files=[punch_file(punches), summary]))


@pytest.fixture
def login():
    def become(username: str, code: str) -> None:
        if UserRepository().by_username(username) is None:
            UserRepository().add(User(username=username, full_name="Lê Thị Thử"))
        set_current_user(CurrentUser(username, "Lê Thị Thử"))
        SaveMyProfileService().handle(
            SaveMyProfileRequest(employee_code=code, email="t@congty.vn", accept_unknown=True)
        )

    yield become
    set_current_user(None)


def create() -> dict:
    return CreateMyWrappedService().handle(EmptyRequest()).data


def test_my_year(login) -> None:
    load()
    login("mot", "00001")
    assert GetMyWrappedService().handle(EmptyRequest()).data is None, "nothing before the button is pressed"
    mine = create()
    assert mine["earliest"] == {"time": "06:10", "date": WORKDAYS[3].isoformat(), "before": 0}
    assert mine["latest"] == {"time": "21:30", "date": WORKDAYS[3].isoformat(), "after": 0}
    assert mine["closeCall"] == {"seconds": 12, "time": "07:59:48", "shift": "08:00", "date": WORKDAYS[2].isoformat()}
    assert mine["leave"] == {"days": 2, "from": "2026-11-02", "to": "2026-11-03"}
    assert mine["streak"] == {"days": 11, "from": "2026-10-16", "to": "2026-10-30"}, "leave breaks it, weekends do not"
    assert mine["typical"] == {"in": "07:50", "out": "17:05"}
    assert mine["lucky"] == {"time": "07:50", "times": len(WORKDAYS) - 5}
    assert (mine["workedDays"], mine["overtime"]["hours"]) == (len(WORKDAYS) - 3, 0)
    assert len(mine["days"]) == 365 and mine["days"][FIRST.timetuple().tm_yday - 1] == "f"
    assert [mine["days"].count(k) for k in "lh"] == [2, 1]
    assert mine["holidays"] == {"days": 1, "list": [{"name": "Ngày lễ khác", "days": 1}]}


def test_me_among_the_others(login) -> None:
    load()
    login("ba", "00003")
    mine = create()
    assert mine["buddy"]["gapIn"] == mine["buddy"]["gapOut"] == 0
    # 00001 has 19 ordinary days: too few to be ranked with the others
    assert mine["team"]["size"] == 3 and mine["team"]["me"] == {"early": 1, "full": 1, "hours": 1}
    assert mine["team"]["best"]["hard"]["me"] and mine["overtime"]["hours"] == 2 * (len(WORKDAYS) - 1)
    assert mine["rank"]["early"] == 67, "00004 comes just as early: a tie is not somebody beaten"
    assert mine["team"]["pulse"]["first"]["time"] == "07:30" and len(mine["team"]["pulse"]["times"]) == 3
    assert mine["quiz"] is None, "everybody has the same name in the test files"
    assert "lazy" not in mine["team"]["best"], "nobody is pointed at"
    assert mine["share"]["overtime"] == 33, "the only one with overtime, of the three who are ranked"
    assert mine["company"]["punches"] == 2 * (4 * (len(WORKDAYS) - 1) - len(LEAVE))


def test_numbers_to_compare(login) -> None:
    load()
    login("mot", "00001")
    mine = create()
    assert mine["longest"] == {"date": WORKDAYS[3].isoformat(), "in": "06:10", "out": "21:30", "minutes": 920}
    # 9 hours a day, two days of leave: the 12th day at work reaches 100, all the others were there before
    assert mine["milestones"] == [{"hours": 100, "date": "2026-11-04", "place": 4}]
    assert mine["badges"] == ["streak10", "before7", "after20", "wire"]
    login("ba", "00003")
    assert create()["milestones"][0]["place"] == 1


def test_a_wrapped_of_an_older_shape_is_made_again(login) -> None:
    load()
    login("mot", "00001")
    create()
    table = WrappedRepository()
    table.save_many([w.model_copy(update={"version": 1, "data": {"old": True}}) for w in table.list_all()])
    assert GetMyWrappedService().handle(EmptyRequest()).data is None, "the pages cannot draw it"
    assert "share" in create()


def test_everybody_is_woven_once_and_again_after_new_figures(login) -> None:
    load()
    login("mot", "00001")
    create()
    assert WrappedRepository().count() == 4
    login("hai", "00002")
    assert GetMyWrappedService().handle(EmptyRequest()).data is None, "woven, but this person has not asked for it"
    before = {w.id: w.updated_at for w in WrappedRepository().list_all()}
    create()
    changed = [w.id for w in WrappedRepository().list_all() if w.updated_at != before[w.id]]
    assert changed == ["2026-00002"], "the second person only opens theirs"
    later = punch_file([("00001", FIRST + timedelta(days=40), "07:55:00", "17:05:00", 9)])
    CommitImportService().handle(ImportFilesRequest(files=[later]))
    assert GetMyWrappedService().handle(EmptyRequest()).outdated
    create()
    assert not GetMyWrappedService().handle(EmptyRequest()).outdated and WrappedRepository().count() == 4


def test_the_file_of_an_earlier_month_counts_too(login) -> None:
    load()
    login("mot", "00001")
    days = create()["workedDays"]
    earlier = punch_file([("00001", FIRST - timedelta(days=30), "07:50:00", "17:05:00", 9)])
    CommitImportService().handle(ImportFilesRequest(files=[earlier]))
    assert GetMyWrappedService().handle(EmptyRequest()).outdated
    assert create()["workedDays"] == days + 1


def test_nothing_to_weave(login) -> None:
    with pytest.raises(NotFoundError):
        create()
    load()
    login("la", "77777")
    with pytest.raises(NotFoundError):
        create()


def test_a_second_replica_with_an_old_memory_neither_fails_nor_weaves_again(login, monkeypatch) -> None:
    """The servers run several processes: each one remembers a table for a while after another one changed it."""
    load()
    login("hai", "00002")
    table = WrappedRepository().table.name
    assert WrappedRepository().list_all() == []
    login("mot", "00001")
    create()
    set_current_user(CurrentUser("hai", "Lê Thị Thử"))
    db.cache_table(table, {}, db.data_version())  # what the other process still believes
    assert WrappedRepository().list_all() == []
    monkeypatch.setattr(CreateMyWrappedService, "_weave_everybody", lambda *_: pytest.fail("woven a second time"))
    assert create()["workedDays"]
    login("la", "77777")
    with pytest.raises(NotFoundError):  # no Wrapped for this code: does not start the work again either
        create()
