"""BR-183..BR-187 (extension 2026-12-10): several sales costing files F-15 in one upload (UC-103, UC-104).

Every file is still checked and created alone by the rules of UC-69 / UC-70 (BR-127..BR-131); this class only decides
how many files one upload takes, the state of each file in the table, the duplicate notes and the summary messages."""

from collections.abc import Sequence
from datetime import date

from backend.core.base import BaseBusiness, BaseBusinessRule
from backend.features.woven_costing.models.enums import BatchFileStatus

MAX_FILES = 30  # BR-183: user choice 2026-12-10 ("30 file")


class FileCountRule(BaseBusinessRule[int]):
    """BR-183: 1..30 files per upload (target = number of files chosen)."""

    code = "BR-183"
    message = f"Chọn tối đa {MAX_FILES} file mỗi lần. Bỏ bớt file rồi kiểm tra lại."

    def is_satisfied_by(self, target: int) -> bool:
        return 1 <= target <= MAX_FILES

    def describe_violation(self, target: int) -> str:
        if target < 1:
            return "Chưa chọn file nào."
        return f"Chọn tối đa {MAX_FILES} file mỗi lần (đang chọn {target} file). Bỏ bớt file rồi kiểm tra lại."


class CostsheetBatchBusiness(BaseBusiness[int]):
    def rules(self) -> Sequence[BaseBusinessRule[int]]:
        return (FileCountRule(),)

    def ensure_count(self, count: int) -> None:
        """BR-183: no file is checked when the upload has more than 30 files."""
        FileCountRule().check(count)

    @staticmethod
    def status(errors: Sequence[str], sheet_options: Sequence[str], sheet_name: str, customer: str) -> BatchFileStatus:
        """BR-184: a file with several costing sheets and none chosen first, then errors, then the customer."""
        if len(sheet_options) > 1 and not sheet_name:
            return BatchFileStatus.NEED_SHEET
        if errors:
            return BatchFileStatus.ERROR
        if not customer:
            return BatchFileStatus.NEED_CUSTOMER
        return BatchFileStatus.READY

    @staticmethod
    def draft_status(status: BatchFileStatus, needs: int, items: int) -> BatchFileStatus:
        """BR-244 (2026-12-30): refused, then something to choose, then a draft to adjust, then ready."""
        if status == BatchFileStatus.ERROR:
            return BatchFileStatus.REFUSED
        if status == BatchFileStatus.NEED_SHEET:
            return status
        if needs:
            return BatchFileStatus.NEED_HEADER
        return BatchFileStatus.TO_ADJUST if status == BatchFileStatus.READY and items else status

    @staticmethod
    def error_text(errors: Sequence[str]) -> str:
        """BR-184: the first error of the file + "và <k> lỗi khác" (all errors show when the row is opened)."""
        if not errors:
            return ""
        more = len(errors) - 1
        return errors[0] + (f" và {more} lỗi khác" if more else "")

    @staticmethod
    def notes(names: Sequence[str], earlier: dict[str, tuple[str, date]]) -> list[str]:
        """BR-186: per file, the warning that it already made a costsheet (4.31 of a costsheet not cancelled,
        ``earlier``: file name -> (costsheet number, upload day)) and / or has the name of an earlier row."""
        notes: list[str] = []
        first: dict[str, int] = {}
        for index, name in enumerate(names):
            parts = []
            if name in earlier:
                number, day = earlier[name]
                parts.append(f"File này đã tạo costsheet {number} ngày {day:%d/%m/%Y}.")
            if name in first:
                parts.append(f"Trùng tên file với dòng {first[name] + 1}.")
            else:
                first[name] = index
            notes.append(" ".join(parts))
        return notes

    @staticmethod
    def ticked_by_default(status: BatchFileStatus, note: str) -> bool:
        """BR-186 / BR-187: ready files are ticked, except the duplicates (sales tick them when they want)."""
        return status in (BatchFileStatus.READY, BatchFileStatus.TO_ADJUST) and not note

    @staticmethod
    def created_message(created: int, failed: int, to_adjust: int = 0) -> str:
        """BR-187, BR-244."""
        message = f"Đã tạo {created} costsheet nháp từ {created} file."
        if to_adjust:
            message = f"Đã tạo {created} costsheet nháp: {created - to_adjust} sẵn sàng, {to_adjust} cần điều chỉnh."
        if failed:
            message += f" {failed} file không tạo được: xem cột Lý do."
        return message
