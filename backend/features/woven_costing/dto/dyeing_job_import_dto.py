"""DTOs of UC-97..UC-99 (extension 2026-12-08): dyeing job order from the sales NGC Excel file F-20."""

from datetime import datetime
from decimal import Decimal

from pydantic import Field

from backend.core.base import BaseDTO, BaseRequestDTO, BaseResponseDTO, UploadedFileDTO
from backend.features.woven_costing.dto.costsheet_import_dto import AnomalyDTO


class DyeingJobFileRequest(BaseRequestDTO):
    """UC-97 / UC-98."""

    file: UploadedFileDTO
    customer_name: str = ""  # BR-161: the customer sales chose on the screen (wins over the file)


class DyeingJobImportRequest(BaseRequestDTO):
    """UC-99."""

    job_id: str


class JobImportLineDTO(BaseDTO):
    line_no: int
    item_code: str = ""
    style: str = ""
    oc_no: str = ""
    dye_material: str = ""
    color_level: str = ""
    stages: str = ""
    features: str = ""
    quantity_m: Decimal | None = None
    job_price_vnd: Decimal | None = None
    quoted: bool = False


class JobCompareRowDTO(BaseDTO):
    line_no: int
    item_code: str = ""
    total_excel: Decimal | None = None
    total_app: Decimal | None = None
    finished_excel: Decimal | None = None
    finished_app: Decimal | None = None
    gp_pct_excel: Decimal | None = None
    gp_pct_app: Decimal | None = None
    difference: Decimal | None = None
    difference_pct: Decimal | None = None
    flagged: bool = False


class DyeingJobImportResponse(BaseResponseDTO):
    """UC-97 result (``errors`` -> no job order can be created) and UC-98 result (``job_id`` set)."""

    file_name: str = ""
    errors: list[str] = Field(default_factory=list)
    contract_no: str = ""
    customer_name: str = ""
    customer_missing: bool = False
    file_customer: str = ""
    job_form: str = ""
    excel_exchange_rate: Decimal | None = None
    lines: list[JobImportLineDTO] = Field(default_factory=list)
    compare_rows: list[JobCompareRowDTO] = Field(default_factory=list)
    anomalies: list[AnomalyDTO] = Field(default_factory=list)
    job_id: str = ""
    job_no: str = ""
    message: str = ""

    @property
    def can_create(self) -> bool:
        return not self.errors and bool(self.lines) and bool(self.customer_name)  # BR-161


class DyeingJobImportViewResponse(BaseResponseDTO):
    """UC-99: ``found`` False for a job order made by hand."""

    found: bool = False
    file_name: str = ""
    uploaded_by_name: str = ""
    uploaded_at: datetime | None = None
    job_form: str = ""
    excel_exchange_rate: Decimal | None = None
    compare_rows: list[JobCompareRowDTO] = Field(default_factory=list)
    anomalies: list[AnomalyDTO] = Field(default_factory=list)
