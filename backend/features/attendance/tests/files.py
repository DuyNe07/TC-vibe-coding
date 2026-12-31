"""Small files shaped like the ones of HR (invented people)."""

from datetime import date, timedelta
from io import BytesIO

from openpyxl import Workbook

from backend.core.base import UploadedFileDTO

PUNCH_HEADER = [
    None, " MA NV", "HỌ TÊN", "NGÀY", "CA", "BP", "GIỜ VÀO", "GIỜ RA", "GIỜ BẤM VÀO", "GIỜ BẤM RA", "X HC", "TỔNG GIỜ THỰC TẾ",
]  # fmt: skip
FIRST = date(2026, 11, 16)  # a Monday


def _file(filename: str, rows: list[list[object]]) -> UploadedFileDTO:
    book = Workbook()
    for row in rows:
        book.active.append(row)
    buffer = BytesIO()
    book.save(buffer)
    return UploadedFileDTO(filename=filename, content=buffer.getvalue())


def punch_file(
    rows: list[tuple[str, date, str | None, str | None, float]], *, shift: str = "CaHC", name: str = "Lê Thị Thử"
) -> UploadedFileDTO:
    """Rows: (employee code, day, punch in, punch out, hours)."""
    body = [[None, c, name, d, shift, "LTEST", "08:00:00", "17:00:00", i, o, h, h] for c, d, i, o, h in rows]
    return _file("IN_OUT.xlsx", [[None], PUNCH_HEADER, *body])


def summary_file(
    people: dict[str, list[list[str]]],
    *,
    first: date = FIRST,
    length: int = 5,
    filename: str = "CHAM CONG.xlsx",
    titled: bool = True,
    calculated: bool = True,
) -> UploadedFileDTO:
    """``people``: code -> one or two rows of day cells. All of them are in Khối Thử > Phòng Thử > Nhóm A."""
    days = [first + timedelta(days=n) for n in range(length)]
    title = (
        f"Từ ngày {first.day} tháng {first.month} năm {first.year}       "
        f"Đến ngày {days[-1].day} tháng {days[-1].month} năm {days[-1].year}"
    )
    pad = [None] * length
    rows: list[list[object]] = [
        ["CÔNG TY THỬ", None, f"{days[0]:%d/%m/%Y}", f"{days[-1]:%d/%m/%Y}"], [title if titled else None],
        ["STT", "Mã NV ", "Họ tên nhân viên", *(f"{d:%d/%m}" for d in days), "Code23", "Ngày công quy định", "Công hưởng lương", "Ngày phép"],
        ["Khối Thử"], ["     Phòng Thử"], ["          Nhóm cũ"], ["          Nhóm cũ", None, None, *pad, None, 26, 1, 0],
        ["          Nhóm A"],
    ]  # fmt: skip
    number = 0
    for code, lines in people.items():
        for index, cells in enumerate(lines):
            number += 1
            totals = [26, 5.5, 1] if index == 0 and calculated else [0, 0, 0]
            rows.append([number, code, "Lê Thị Thử", *cells, "9,X_HC", *totals])
    rows += [
        ["          Nhóm A", None, None, *pad, None, 26, 5.5, 1],
        ["     Phòng Thử", None, None, *pad, None, 26, 5.5, 1],
    ]
    return _file(filename, rows)
