"""DTOs of UC-69..UC-71 (extension 2026-12-02): costsheet from the sales Excel file F-15."""

from datetime import date, datetime
from decimal import Decimal

from pydantic import Field

from backend.core.base import BaseDTO, BaseRequestDTO, BaseResponseDTO, UploadedFileDTO
from backend.features.woven_costing.models.enums import (
    AdjustKind,
    BatchFileStatus,
    DyePlant,
    PriceType,
    YarnDirection,
    YarnPairStatus,
)


class HeaderChoiceDTO(BaseDTO):
    """BR-242, BR-245 (2026-12-30): chosen on the upload box; empty = as in the file."""

    market: str = ""
    order_type: str = ""
    sale_form: str = ""
    order_meters: Decimal | None = None


class CostsheetFileRequest(BaseRequestDTO):
    """UC-69 / UC-70."""

    file: UploadedFileDTO
    price_type: PriceType = PriceType.FOB
    sheet_name: str = ""  # fix 2026-12-03 (4a): the costing sheet sales chose when the file has several
    customer_name: str = ""  # BR-161 (2026-12-08): the customer sales chose on the screen (wins over the file)
    auto_price_type: bool = False  # BR-185 (2026-12-10): take the price type from the F&I cell of the file
    as_draft: bool = False  # BR-242 (2026-12-30): errors sales can fix become items of the draft
    choice: HeaderChoiceDTO = Field(default_factory=HeaderChoiceDTO)


class CostsheetImportRequest(BaseRequestDTO):
    """UC-71."""

    costsheet_id: str


class CompareRowDTO(BaseDTO):
    part: str
    excel: Decimal | None = None
    app: Decimal | None = None
    difference: Decimal | None = None
    difference_pct: Decimal | None = None
    flagged: bool = False
    is_percent: bool = False


class AnomalyDTO(BaseDTO):
    group: str
    content: str
    in_file: str = ""
    app_value: str = ""


class ImportYarnDTO(BaseDTO):
    direction: str
    yarn_name: str
    ratio: Decimal = Decimal(0)
    price_vnd: Decimal | None = None
    waste_rate: Decimal = Decimal(0)
    tax_rate: Decimal = Decimal(0)  # BR-160 (2026-12-08)
    is_twisted: bool = False
    is_sized: bool = False


class ImportTwistDTO(BaseDTO):
    direction: str
    fiber_system: str = ""
    count: str = ""
    twist: int | None = None
    quantity_kg: Decimal | None = None


class ImportConeDTO(BaseDTO):
    count: str = ""
    quantity_kg: Decimal | None = None


class AdjustItemDTO(BaseDTO):
    """4.45 one thing of the file still to adjust."""

    id: str
    kind: AdjustKind
    cell: str = ""
    label: str = ""
    in_file: str = ""
    direction: YarnDirection | None = None
    yarn_name: str = ""
    price: Decimal | None = None


class NamePairDTO(BaseDTO):
    """BR-236: two names that may be one yarn."""

    direction: YarnDirection
    file_name: str
    app_name: str
    status: YarnPairStatus | None = None
    reason: str = ""


class CostsheetImportResponse(BaseResponseDTO):
    """UC-69 result (``errors`` -> no costsheet can be created) and UC-70 result (``costsheet_id`` set)."""

    file_name: str = ""
    template: DyePlant | None = None
    errors: list[str] = Field(default_factory=list)
    sheet_name: str = ""
    sheet_options: list[str] = Field(default_factory=list)  # fix 2026-12-03 (4a): costing sheets to choose from
    customer_name: str = ""
    customer_missing: bool = False  # BR-161: show the "Khách hàng" box (the file customer cannot be used)
    file_customer: str = ""
    tcfno: str = ""
    fabric_name: str = ""
    order_meters: Decimal | None = None
    sale_form: str = ""
    costing_date: date | None = None
    price_type: PriceType | None = None
    yarns: list[ImportYarnDTO] = Field(default_factory=list)
    twists: list[ImportTwistDTO] = Field(default_factory=list)
    cones: list[ImportConeDTO] = Field(default_factory=list)
    dyeing_stages: list[str] = Field(default_factory=list)
    compare_rows: list[CompareRowDTO] = Field(default_factory=list)
    anomalies: list[AnomalyDTO] = Field(default_factory=list)
    costsheet_id: str = ""
    costsheet_no: str = ""
    message: str = ""
    order_type: str = ""
    market: str = ""
    needs: list[str] = Field(default_factory=list)  # BR-242: market / order_type / sale_form / order_meters
    adjustments: list[AdjustItemDTO] = Field(default_factory=list)
    name_pairs: list[NamePairDTO] = Field(default_factory=list)

    @property
    def can_create(self) -> bool:
        return not self.errors and not self.needs and self.template is not None and bool(self.customer_name)  # BR-161


class CostsheetImportViewResponse(BaseResponseDTO):
    """UC-71: ``found`` False for a costsheet made by hand."""

    found: bool = False
    file_name: str = ""
    uploaded_by_name: str = ""
    uploaded_at: datetime | None = None
    template: DyePlant | None = None
    compare_rows: list[CompareRowDTO] = Field(default_factory=list)
    anomalies: list[AnomalyDTO] = Field(default_factory=list)


# ---- UC-103, UC-104 (extension 2026-12-10): several files in one upload ---------------------------------------------
class CostsheetFilesRequest(BaseRequestDTO):
    """UC-103: the files of one upload (BR-183: 1..30)."""

    files: list[UploadedFileDTO] = Field(default_factory=list)
    sheet_names: list[str] = Field(default_factory=list)  # BR-184: costing sheet chosen per file (same order)
    choices: list[HeaderChoiceDTO] = Field(default_factory=list)  # BR-242, BR-245, same order
    as_draft: bool = False


class CostsheetBatchRowDTO(BaseDTO):
    """One file of UC-103 (BR-184..BR-186); ``result`` is the UC-69 check of the file."""

    row_no: int
    status: BatchFileStatus
    error_text: str = ""
    note: str = ""
    ticked: bool = False
    result: CostsheetImportResponse

    def _part(self, part: str) -> CompareRowDTO | None:
        return next((r for r in self.result.compare_rows if r.part == part), None)

    @property
    def sell(self) -> CompareRowDTO | None:
        return self._part("Giá bán")

    @property
    def gp(self) -> CompareRowDTO | None:
        return self._part("GP %")


class CostsheetBatchCheckResponse(BaseResponseDTO):
    rows: list[CostsheetBatchRowDTO] = Field(default_factory=list)
    message: str = ""

    def count(self, *statuses: BatchFileStatus) -> int:
        return sum(1 for r in self.rows if r.status in statuses)


class CostsheetBatchItemDTO(BaseDTO):
    """UC-104: one row of the table as sales left it (``reason`` = the check result shown for a row not created)."""

    row_no: int
    create: bool = False
    request: CostsheetFileRequest
    reason: str = ""


class CostsheetBatchCreateRequest(BaseRequestDTO):
    items: list[CostsheetBatchItemDTO] = Field(default_factory=list)


class CostsheetBatchResultDTO(BaseDTO):
    """One row of the result table and of F-21."""

    row_no: int
    file_name: str
    tcfno: str = ""
    customer_name: str = ""
    template: DyePlant | None = None
    price_type: PriceType | None = None
    created: bool = False
    costsheet_id: str = ""
    costsheet_no: str = ""
    reason: str = ""
    to_adjust: int = 0  # BR-244


class CostsheetBatchCreateResponse(BaseResponseDTO):
    rows: list[CostsheetBatchResultDTO] = Field(default_factory=list)
    created: int = 0
    failed: int = 0
    message: str = ""


class CostsheetBatchExportRequest(BaseRequestDTO):
    """F-21: the result rows of UC-104."""

    rows: list[CostsheetBatchResultDTO] = Field(default_factory=list)
