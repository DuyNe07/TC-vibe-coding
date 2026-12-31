"""Responses of UC-69..UC-71 (extension 2026-12-02)."""

from backend.core.base import BaseBuilder
from backend.features.woven_costing.dto.costsheet_import_dto import (
    AdjustItemDTO,
    AnomalyDTO,
    CompareRowDTO,
    CostsheetImportResponse,
    CostsheetImportViewResponse,
    ImportConeDTO,
    ImportTwistDTO,
    ImportYarnDTO,
    NamePairDTO,
)
from backend.features.woven_costing.models.adjustment import AdjustItem
from backend.features.woven_costing.models.costsheet_import import (
    Anomaly,
    CompareRow,
    CostsheetImport,
    ExcelGrid,
    ImportedSheet,
    ImportOutcome,
)
from backend.features.woven_costing.models.enums import DyePlant, PriceType


def compare_rows(rows: list[CompareRow]) -> list[CompareRowDTO]:
    return [CompareRowDTO(**r.model_dump()) for r in rows]


def adjust_rows(rows: list[AdjustItem]) -> list[AdjustItemDTO]:
    return [AdjustItemDTO(**{name: getattr(i, name) for name in AdjustItemDTO.model_fields}) for i in rows]


def anomaly_rows(rows: list[Anomaly]) -> list[AnomalyDTO]:
    return [AnomalyDTO(**a.model_dump()) for a in rows]


class CostsheetImportResponseBuilder(BaseBuilder[CostsheetImportResponse]):
    def __init__(
        self, file_name: str, outcome: ImportOutcome, price_type: PriceType, message: str = "",
        costsheet_id: str = "", costsheet_no: str = "", grid: ExcelGrid | None = None,
    ) -> None:  # fmt: skip
        self.file_name = file_name
        self.grid = grid
        self.outcome = outcome
        self.price_type = price_type
        self.message = message
        self.costsheet_id = costsheet_id
        self.costsheet_no = costsheet_no

    def file_customer(self) -> str:
        """BR-161: the customer name written in the file (E4), as read."""
        value = self.grid.cells.get("E4") if self.grid else None
        return str(value).strip() if value is not None else ""

    def build(self) -> CostsheetImportResponse:
        o = self.outcome
        imported: ImportedSheet = o.imported
        sheet = o.sheet
        h = imported.header
        response = CostsheetImportResponse(
            file_name=self.file_name, template=imported.template, errors=o.errors, customer_name=h.customer_name,
            customer_missing=o.customer_missing, file_customer=self.file_customer(),
            tcfno=h.tcfno, order_meters=h.order_meters, sale_form=h.sale_form, costing_date=h.costing_date,
            price_type=self.price_type, compare_rows=compare_rows(o.compare), anomalies=anomaly_rows(o.anomalies),
            costsheet_id=self.costsheet_id, costsheet_no=self.costsheet_no, message=self.message,
            sheet_name=self.grid.sheet_name if self.grid else "",
            sheet_options=self.grid.sheet_options if self.grid else [],
            order_type=h.order_type, market=h.market, needs=o.needs, adjustments=adjust_rows(o.adjustments),
            name_pairs=[NamePairDTO(**p.model_dump()) for p in o.suggestions],
        )  # fmt: skip
        if sheet is None:
            return response
        stages = (
            [s.name for s in sheet.tcdn_dyeing.extra_stages]
            if sheet.dye_plant == DyePlant.TCDN
            else list(sheet.hcm_dyeing.special_stages)
        )
        return response.model_copy(
            update={
                "fabric_name": sheet.fabric_snapshot.fabric_name,
                "costing_date": sheet.costing_date,
                "yarns": [
                    ImportYarnDTO(
                        direction=y.direction.value,
                        yarn_name=y.yarn_name,
                        ratio=y.ratio,
                        price_vnd=y.price_vnd or None,
                        waste_rate=y.waste_rate,
                        tax_rate=y.tax_rate,
                        is_twisted=y.is_twisted,
                        is_sized=y.is_sized,
                    )  # fmt: skip
                    for y in sheet.yarn_lines
                ],
                "twists": [
                    ImportTwistDTO(
                        direction=t.direction,
                        fiber_system=t.fiber_system.value if t.fiber_system else "",
                        count=t.count,
                        twist=t.twist,
                        quantity_kg=t.quantity_kg,
                    )  # fmt: skip
                    for t in sheet.twist_lines
                ],
                "cones": [ImportConeDTO(count=c.count, quantity_kg=c.quantity_kg) for c in sheet.weaving.cone_lines],
                "dyeing_stages": stages,
            }
        )


class SheetChoiceResponseBuilder(BaseBuilder[CostsheetImportResponse]):
    """UC-69 (fix 2026-12-03, 4a): the file has several costing sheets, sales choose one first."""

    def __init__(self, grid: ExcelGrid, price_type: PriceType, message: str) -> None:
        self.grid = grid
        self.price_type = price_type
        self.message = message

    def build(self) -> CostsheetImportResponse:
        return CostsheetImportResponse(
            file_name=self.grid.file_name, errors=[self.message], sheet_options=self.grid.sheet_options,
            price_type=self.price_type, message="Chọn trang tính giá cần tải.",
        )  # fmt: skip


class CostsheetImportViewBuilder(BaseBuilder[CostsheetImportViewResponse]):
    def __init__(self, record: CostsheetImport | None) -> None:
        self.record = record

    def build(self) -> CostsheetImportViewResponse:
        r = self.record
        if r is None:
            return CostsheetImportViewResponse()
        return CostsheetImportViewResponse(
            found=True, file_name=r.file_name, uploaded_by_name=r.uploaded_by_name or r.uploaded_by,
            uploaded_at=r.created_at, template=r.template, compare_rows=compare_rows(r.compare_rows),
            anomalies=anomaly_rows(r.anomalies),
        )  # fmt: skip
