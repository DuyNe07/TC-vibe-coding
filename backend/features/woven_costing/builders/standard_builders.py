"""Rows of the yarn names (UC-117) and the Excel file of the codes whose two sources differ (BR-238)."""

from backend.core.base import BaseBuilder, FileDownloadDTO, MimeType
from backend.features.woven_costing.builders.fabric_compare_builder import yarn_rows
from backend.features.woven_costing.dto.standard_dto import YarnNameRowDTO
from backend.features.woven_costing.models.fabric_source import FabricSet
from backend.features.woven_costing.models.yarn_names import YarnNamePair
from backend.shared.file_io import ExcelWriter

COLUMNS = ("Mã vải", "Tên vải", "Hướng", "Sợi WFX", "Tỷ lệ WFX (%)", "Sợi Peace", "Tỷ lệ Peace (%)")


def yarn_name_row(p: YarnNamePair) -> YarnNameRowDTO:
    return YarnNameRowDTO(
        id=p.id, name_a=p.name_a, name_b=p.name_b, status=p.status, different_count=p.different_count, reason=p.reason,
        tcfno=p.tcfno, file_name=p.file_name, requested_by_name=p.requested_by_name or p.requested_by,
        requested_at=p.created_at, decided_by_name=p.decided_by_name or p.decided_by, decided_at=p.decided_at,
    )  # fmt: skip


class FabricDifferencesFileBuilder(BaseBuilder[FileDownloadDTO]):
    def __init__(self, fabrics: list[FabricSet], file_name: str) -> None:
        self.fabrics = fabrics
        self.file_name = file_name

    def build(self) -> FileDownloadDTO:
        rows = [
            dict(zip(COLUMNS, (f.base.tcfno, f.base.fabric_name, str(y.direction), y.wfx,
                               y.wfx_ratio * 100 if y.wfx_ratio is not None else None, y.peace,
                               y.peace_ratio * 100 if y.peace_ratio is not None else None), strict=True))
            for f in self.fabrics
            for y in yarn_rows(*f.sources)
            if y.different
        ] or [dict.fromkeys(COLUMNS)]  # fmt: skip
        return FileDownloadDTO(filename=self.file_name, content=ExcelWriter().write({"Khac soi": rows}),
                               mime_type=MimeType.XLSX)  # fmt: skip
