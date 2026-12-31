"""UC-01 .. UC-03: reading the files, replacing older figures, notes (BR-02)."""

from datetime import date, timedelta

import pytest

from backend.core.base import EmptyRequest, UploadedFileDTO
from backend.features.attendance.dto.import_dto import ImportFilesRequest, ImportFilesResponse
from backend.features.attendance.dto.overview_dto import OverviewRequest
from backend.features.attendance.dto.timesheet_dto import PersonTimesheetRequest
from backend.features.attendance.exceptions import AttendanceFileError
from backend.features.attendance.repositories.timesheet_repository import TimesheetRepository
from backend.features.attendance.services.commit_import_service import CommitImportService
from backend.features.attendance.services.get_overview_service import GetOverviewService
from backend.features.attendance.services.get_person_timesheet_service import GetPersonTimesheetService
from backend.features.attendance.services.list_imports_service import ListImportsService
from backend.features.attendance.services.preview_import_service import PreviewImportService
from backend.features.attendance.tests.files import FIRST, punch_file, summary_file

CODE = "01234"
FULL = "9,X_HC"


def save(*files: UploadedFileDTO, data_date: date | None = None) -> ImportFilesResponse:
    return CommitImportService().handle(ImportFilesRequest(files=list(files), data_date=data_date))


def person():
    return GetPersonTimesheetService().handle(PersonTimesheetRequest(employee_code=CODE)).person


def test_both_files_meet_on_one_day() -> None:
    punches = punch_file([(CODE, FIRST, "07:53:49", "17:08:26", 9), (CODE, FIRST + timedelta(days=1), None, None, 0)])
    result = save(punches, summary_file({CODE: [[FULL, "8,F", "", "", ""]]}))
    assert [(f.kind, f.new_days) for f in result.files] == [("Chi tiết vào ra", 2), ("Bảng chấm công HR", 5)]
    view = person()
    assert view.team == "Phòng Thử › Nhóm A", "a closed unit (Nhóm cũ) is not part of the path"
    assert (view.days[0].label, view.days[0].times) == ("Đủ công", "07:53 – 17:08")
    assert (view.days[1].label, view.days[1].note) == ("Nghỉ phép", ""), "the status says enough"
    assert "5,5 công hưởng lương" in view.hr_text


def test_two_rows_of_an_employee_are_one_day() -> None:
    save(summary_file({CODE: [["8,X", "", "", "", ""], ["2,OT15N;2,OT15", "", "", "", ""]]}))
    assert person().days[0].hours_text == "Đi làm 8 giờ, Tăng ca đêm 2 giờ, Tăng ca 2 giờ"


def test_second_file_adds_the_leave_and_leaves_a_note() -> None:
    save(summary_file({CODE: [[FULL, "", FULL, FULL, FULL]]}), data_date=date(2026, 12, 7))
    second = summary_file({CODE: [[FULL, "8,F", FULL, "4,X_HC", FULL]]})
    request = ImportFilesRequest(files=[second], data_date=date(2026, 12, 15))
    preview = PreviewImportService().handle(request)
    assert (preview.files[0].changed_days, preview.files[0].same_days) == (2, 3)
    assert person().days[1].label == "Chưa có công", "a preview stores nothing"
    save(second, data_date=date(2026, 12, 15))
    day = person().days[1]
    assert (day.label, day.note, person().days[3].note) == ("Nghỉ phép", "Bù phép", "Điều chỉnh")
    told = [
        (c.day.day, c.before, c.after, c.data_day, c.note)
        for c in GetOverviewService().handle(OverviewRequest()).changes
    ]
    assert told == [
        (17, "", "Nghỉ phép 8 giờ", "15/12", "Bù phép"),
        (19, "Đi làm 9 giờ", "Đi làm 4 giờ", "15/12", "Điều chỉnh"),
    ]


def test_leave_taken_back_and_leave_too_short() -> None:
    save(summary_file({CODE: [["8,F", "8,F", FULL, FULL, FULL]]}), data_date=date(2026, 12, 7))
    save(summary_file({CODE: [["", "4,F", FULL, FULL, FULL]]}), data_date=date(2026, 12, 15))
    first, second = person().days[:2]
    assert (first.label, first.note) == ("Chưa có công", "Rút phép")
    assert (second.label, second.note) == ("Thiếu giờ", "Hụt phép, Rút phép")


def test_an_older_file_loaded_late_never_wins() -> None:
    save(summary_file({CODE: [["8,F", FULL, FULL, FULL, FULL]]}), data_date=date(2026, 12, 15))
    result = save(summary_file({CODE: [["", FULL, FULL, FULL, FULL]]}), data_date=date(2026, 12, 7))
    assert (result.files[0].older_days, result.files[0].changed_days) == (1, 0)
    day = person().days[0]
    assert day.label == "Nghỉ phép"
    assert day.note == "", "not a leave taken back or added"
    kept = GetOverviewService().handle(OverviewRequest()).changes
    assert [(c.after, c.data_day, c.note) for c in kept] == [("Nghỉ phép 8 giờ", "15/12", "Giữ bản mới hơn")]
    save(summary_file({CODE: [["", FULL, FULL, FULL, FULL]]}), data_date=date(2026, 12, 7))
    assert len(GetOverviewService().handle(OverviewRequest()).changes) == 1, "loading the old file again adds nothing"


def test_the_same_file_twice_changes_nothing() -> None:
    file = summary_file({CODE: [[FULL, "8,F", "", FULL, FULL]]})
    save(file)
    result = save(file)
    assert (result.files[0].same_days, result.files[0].changed_days, result.change_count) == (5, 0, 0)
    assert len(TimesheetRepository().list_all()) == 1
    assert len(ListImportsService().handle(EmptyRequest()).items) == 2


def test_same_closing_date_the_later_upload_wins() -> None:
    save(summary_file({CODE: [["", FULL, FULL, FULL, FULL]]}))
    save(summary_file({CODE: [["8,F", FULL, FULL, FULL, FULL]]}))
    assert person().days[0].label == "Nghỉ phép"


def test_a_file_over_the_change_of_cycle_is_split() -> None:
    save(summary_file({CODE: [[FULL] * 20]}, first=date(2026, 12, 14), length=20))
    sheets = {s.period_key: s for s in TimesheetRepository().list_all()}
    assert {key: len(s.days) for key, s in sheets.items()} == {"2026-12": 2, "2026-12b": 16, "2027-01": 2}
    assert all(s.hr is None for s in sheets.values()), "totals over several periods belong to none of them"


def test_totals_not_calculated_do_not_replace_the_ones_of_hr() -> None:
    save(summary_file({CODE: [[FULL] * 5]}))
    save(summary_file({CODE: [[FULL] * 5]}, calculated=False))
    assert "5,5 công hưởng lương" in person().hr_text


def test_the_dates_are_found_without_the_title() -> None:
    preview = PreviewImportService().handle(
        ImportFilesRequest(files=[summary_file({CODE: [[FULL] * 5]}, titled=False)])
    )
    assert (preview.files[0].first_day, preview.files[0].new_days) == (FIRST, 5)


def test_first_and_corrected_file_in_one_upload_are_pointed_out() -> None:
    first = summary_file({CODE: [[FULL, "", FULL, FULL, FULL]]}, filename="lan 1.xlsx")
    second = summary_file({CODE: [[FULL, "8,F", FULL, FULL, FULL]]}, filename="lan 2.xlsx")
    preview = PreviewImportService().handle(ImportFilesRequest(files=[second, first]))
    assert [f.clashes for f in preview.files] == [0, 1]
    longer = summary_file({CODE: [[FULL, "8,F", FULL, FULL, FULL, "", ""]]}, length=7)
    request = ImportFilesRequest(files=[longer, first], data_date=date(2026, 12, 31))
    assert [f.clashes for f in PreviewImportService().handle(request).files] == [0, 0]
    save(longer, first, data_date=date(2026, 12, 31))
    assert person().days[1].label == "Nghỉ phép", "the file covering more days is the newer one"


def test_corrected_hours_of_the_machine_are_a_change() -> None:
    save(punch_file([(CODE, FIRST, "08:00:00", "17:00:00", 4)]))
    result = save(punch_file([(CODE, FIRST, "08:00:00", "17:00:00", 9)]))
    assert result.files[0].changed_days == 1
    assert "4 giờ" in result.changes[0].before and "9 giờ" in result.changes[0].after


def test_a_partial_correction_keeps_the_totals_of_the_period() -> None:
    save(summary_file({CODE: [[FULL] * 10]}, length=10))
    save(summary_file({CODE: [[FULL] * 3]}, first=date(2026, 11, 23), length=3), data_date=date(2026, 12, 20))
    assert "từ 16/11 đến 25/11" in person().hr_text


def test_only_the_summary_says_nothing_about_punches() -> None:
    save(summary_file({CODE: [[FULL, "", FULL, FULL, FULL]]}))
    view = person()
    assert view.no_machine and view.days[0].label == "Đủ công"
    assert (view.days[1].label, view.days[1].time_in) == ("Chưa có công", "")
    everybody = GetOverviewService().handle(OverviewRequest())
    assert (everybody.people[0].missing_punch_days, everybody.daily[1].missing_punch) == (0, 0)
    assert everybody.people[0].action_days == 1, "still a day to clear up with HR"


def test_nobody_punched_on_a_day_the_machine_file_covers() -> None:
    save(punch_file([(CODE, FIRST + timedelta(days=n), "07:50:00", "17:05:00", 9) for n in (0, 2)]))
    save(summary_file({CODE: [[FULL, "", FULL, "", ""]]}))
    absent, later = person().days[1], person().days[3]
    assert (absent.label, absent.time_in, absent.time_out) == ("Thiếu vân tay", "--:--", "--:--")
    assert later.label == "Chưa có công", "after the last day of the machine file"


def test_an_older_machine_file_loaded_late_is_no_update() -> None:
    save(punch_file([(CODE, FIRST, "07:50:00", "17:10:00", 9)]), data_date=date(2026, 12, 15))
    save(punch_file([(CODE, FIRST, "07:50:00", None, 0)]), data_date=date(2026, 12, 5))
    assert (person().days[0].label, person().days[0].note) == ("Đủ công", "")


def test_a_day_that_cannot_be_read_is_named() -> None:
    good = punch_file([(CODE, "1/12/2026 00:00", "08:00:00", "17:00:00", 9)])
    assert PreviewImportService().handle(ImportFilesRequest(files=[good])).files[0].first_day == date(2026, 12, 1)
    bad = punch_file([(CODE, FIRST, "08:00:00", "17:00:00", 9), (CODE, "hôm qua", "08:00:00", "17:00:00", 9)])
    assert "hôm qua" in PreviewImportService().handle(ImportFilesRequest(files=[bad])).files[0].error


def test_unexcused_absence_is_not_a_leave_added() -> None:
    save(summary_file({CODE: [["", "8,NK", FULL, FULL, FULL]]}), data_date=date(2026, 12, 7))
    save(summary_file({CODE: [["8,NK", "8,F", FULL, FULL, FULL]]}), data_date=date(2026, 12, 15))
    assert [d.note for d in person().days[:2]] == ["Điều chỉnh", "Bù phép"]


def test_unreadable_files_are_named() -> None:
    wrong = UploadedFileDTO(filename="ghi-chu.xlsx", content=b"not excel")
    good = summary_file({CODE: [[FULL] * 5]})
    preview = PreviewImportService().handle(ImportFilesRequest(files=[wrong, good]))
    assert [bool(f.error) for f in preview.files] == [False, True]
    assert "ghi-chu.xlsx" in preview.files[1].error
    with pytest.raises(AttendanceFileError):
        save(good, wrong)
    assert TimesheetRepository().list_all() == [], "all files or none"


def test_a_wrong_kind_of_workbook_is_refused() -> None:
    from backend.features.attendance.tests.files import _file

    preview = PreviewImportService().handle(ImportFilesRequest(files=[_file("gia.xlsx", [["Mã", "Giá"], ["A", 1]])]))
    assert "không phải file chi tiết vào ra" in preview.files[0].error


def test_the_date_shown_is_the_closing_date_of_hr_not_the_day_of_the_upload() -> None:
    def shown() -> set[date | None]:
        found = GetPersonTimesheetService().handle(PersonTimesheetRequest(employee_code=CODE))
        return {found.data_date, GetOverviewService().handle(OverviewRequest()).data_date}

    save(summary_file({CODE: [[FULL] * 5]}))
    assert shown() == {FIRST + timedelta(days=4)}, "nothing entered: the last day in the file"
    save(summary_file({CODE: [[FULL] * 5]}), data_date=date(2026, 12, 15))
    save(summary_file({CODE: [["", FULL, FULL, FULL, FULL]]}), data_date=date(2026, 12, 7))
    assert shown() == {date(2026, 12, 15)}, "an older file loaded late does not turn the date back"
