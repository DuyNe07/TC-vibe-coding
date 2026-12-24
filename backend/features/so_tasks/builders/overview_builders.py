"""Overview -> screen DTO and Excel file (UC-16, UC-17)."""

import datetime as dt
from io import BytesIO
from typing import Any

from openpyxl import load_workbook

from backend.core.base import BaseBuilder, FileDownloadDTO, MimeType
from backend.features.so_tasks.builders.task_builders import FormOptionsBuilder, TaskRowBuilder
from backend.features.so_tasks.dto.overview_dto import (
    CategoryCountDTO,
    MemberStatusCountDTO,
    MemberSummaryDTO,
    OverviewResponse,
)
from backend.features.so_tasks.models.enums import TaskCategory
from backend.features.so_tasks.models.views import FormOptions, Overview, Summary, TaskView
from backend.shared.file_io import ExcelWriter

NO_VALUE = "-"


class OverviewResponseBuilder(BaseBuilder[OverviewResponse]):
    def __init__(self, options: FormOptions, overview: Overview) -> None:
        self.options = options
        self.overview = overview

    def build(self) -> OverviewResponse:
        data, team = self.overview, self.overview.team
        counts = {
            TaskCategory.AD_HOC: team.ad_hoc,
            TaskCategory.RECURRING: team.recurring,
            TaskCategory.PROJECT: team.project,
        }
        return OverviewResponse(
            options=FormOptionsBuilder(self.options).build(),
            date_from=data.date_from,
            date_to=data.date_to,
            total=team.total,
            done=team.done,
            open=team.open,
            late=team.late,
            on_time_percent=team.on_time_percent,
            by_category=[CategoryCountDTO(category=c, count=n) for c, n in counts.items()],
            by_member_status=[MemberStatusCountDTO(**s.model_dump()) for s in data.by_member_status],
            members=[MemberSummaryDTO(**s.model_dump()) for s in [*data.members, team]],
            late_tasks=[TaskRowBuilder(view).build() for view in data.late_tasks],
        )


class OverviewFileBuilder(BaseBuilder[FileDownloadDTO]):
    """Section 5: sheets ``Cong viec`` and ``Tong hop``."""

    def __init__(self, overview: Overview) -> None:
        self.overview = overview

    def build(self) -> FileDownloadDTO:
        data = self.overview
        content = ExcelWriter().write(
            {
                "Cong viec": [self._task_row(view) for view in data.tasks],
                "Tong hop": [self._summary_row(summary) for summary in [*data.members, data.team]],
            }
        )
        return FileDownloadDTO(
            filename=f"cong-viec-so_{data.date_from:%Y%m%d}_{data.date_to:%Y%m%d}.xlsx",
            content=_finished(content),
            mime_type=MimeType.XLSX,
        )

    @staticmethod
    def _task_row(view: TaskView) -> dict[str, Any]:
        return {
            "Người làm": view.assignee_name,
            "Tên việc": view.title,
            "Phân loại": view.category.value,
            "Dự án": view.project_name,
            "Ngày kế hoạch": view.planned_date,
            "Deadline": view.due_date,
            "Trạng thái": view.status.value,
            "Trễ hạn": "Có" if view.is_late else "",
            "Ưu tiên": view.priority.value,
            "Số giờ dự kiến": view.estimated_hours,
            "Ngày hoàn thành": view.completed_date,
            "Số lần dời ngày": view.move_count,
            "Đang chờ": view.waiting_for,
            "Người tạo": view.created_by_name,
        }

    @staticmethod
    def _summary_row(summary: Summary) -> dict[str, Any]:
        percent = summary.on_time_percent
        return {
            "Người làm": summary.full_name,
            "Tổng số việc": summary.total,
            "Hoàn thành": summary.done,
            "Đang mở": summary.open,
            "Trễ hạn": summary.late,
            "Tỷ lệ đúng hạn (%)": NO_VALUE if percent is None else percent,
            "Phát sinh": summary.ad_hoc,
            "Định kỳ": summary.recurring,
            "Dự án": summary.project,
            "Số giờ dự kiến": summary.hours,
        }


def _finished(content: bytes) -> bytes:
    """Dates as dd/mm/yyyy; a text typed by a user that starts with "=" stays a text, never a formula."""
    workbook = load_workbook(BytesIO(content))
    for sheet in workbook.worksheets:
        for row in sheet.iter_rows(min_row=2):
            for cell in row:
                if isinstance(cell.value, dt.date):
                    cell.number_format = "dd/mm/yyyy"
                elif cell.data_type == "f":
                    cell.data_type = "s"
    buffer = BytesIO()
    workbook.save(buffer)
    return buffer.getvalue()
