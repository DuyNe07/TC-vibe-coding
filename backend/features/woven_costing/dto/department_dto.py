"""Requests / responses of the department review (extension 2026-12-02, UC-56..UC-64, Screens 9 and 10)."""

from datetime import date, datetime
from decimal import Decimal

from pydantic import Field

from backend.core.base import BaseDTO, BaseRequestDTO, BaseResponseDTO, UploadedFileDTO
from backend.features.woven_costing.models.enums import (
    CostsheetStatus,
    Department,
    RequestKind,
    RequestStatus,
    ReviewDocType,
    ReviewSource,
    ReviewStatus,
)


class PlantProcessDTO(BaseDTO):
    oc_no: str = ""
    item_code: str = ""
    dye_material: str = ""
    color_level: str = ""
    process: str = ""
    process_date: datetime | None = None
    source: str = ""


class ReviewItemDTO(BaseDTO):
    department: Department
    doc_type: ReviewDocType
    doc_id: str
    doc_no: str
    version: int = 1
    line_no: int = 0
    oc_no: str = ""
    doc_status: CostsheetStatus
    sales_username: str = ""
    sales_name: str = ""
    customer_name: str = ""
    item_code: str = ""
    dye_material: str = ""
    color_level: str = ""
    standard_process: str = ""
    stages: list[str] = Field(default_factory=list)
    features: list[str] = Field(default_factory=list)
    outsourcing: list[str] = Field(default_factory=list)
    dye_cost_per_m: Decimal | None = None
    order_meters: Decimal | None = None
    dye_loss_rate: Decimal | None = None
    special_dye: str = ""
    wr_chemical: str = ""
    blend: str = ""
    extra_cost: str = ""
    width: str = ""
    process_loss: str = ""
    special_costs: list[str] = Field(default_factory=list)
    info: list[str] = Field(default_factory=list)  # weaving department (BR-126)
    submitted_at: datetime | None = None
    status: ReviewStatus = ReviewStatus.WAITING
    reason: str = ""
    reviewed_by_name: str = ""
    reviewed_at: datetime | None = None
    plant: PlantProcessDTO | None = None
    gaps: list[str] = Field(default_factory=list)
    note: str = ""


class ReviewListRequest(BaseRequestDTO):
    department: Department | None = None  # None = the first department of the user
    status: ReviewStatus | None = None  # None = every status
    keyword: str = Field(default="", max_length=100)  # document number, fabric / item code, OC
    customer_name: str = ""
    sales_username: str = ""
    date_from: date | None = None
    date_to: date | None = None


class ReviewListResponse(BaseResponseDTO):
    department: Department | None = None
    departments: list[Department] = Field(default_factory=list)
    items: list[ReviewItemDTO] = Field(default_factory=list)
    waiting_count: int = 0
    rejected_count: int = 0
    done_request_count: int = 0


class ReviewTargetDTO(BaseDTO):
    doc_type: ReviewDocType
    doc_id: str
    line_no: int = 0
    reason: str = Field(default="", max_length=500)


class ReviewActionRequest(BaseRequestDTO):
    """UC-57 / UC-58 one document (or job line); reason required to reject."""

    department: Department
    target: ReviewTargetDTO
    approve: bool = True  # False = reject (UC-58)
    source: ReviewSource = ReviewSource.LIST


class ReviewActionResponse(BaseResponseDTO):
    message: str = ""
    email_note: str = ""  # e-mail extension 2026-12-03: "Đã gửi email cho <n> người."
    email_warning: str = ""  # BR-152


class OcSearchRequest(BaseRequestDTO):
    department: Department
    oc_no: str = Field(min_length=1, max_length=60)


class OcSearchResponse(BaseResponseDTO):
    items: list[ReviewItemDTO] = Field(default_factory=list)
    message: str = ""
    sales_username: str = ""  # suggested / owning sales person when nothing is ready for checking
    sales_name: str = ""
    can_request: bool = False


class SalesRequestDTO(BaseDTO):
    id: str
    request_no: str
    department: Department
    kind: RequestKind
    oc_no: str = ""
    item_code: str = ""
    buyer: str = ""
    doc_id: str = ""
    doc_no: str = ""
    version: int = 0
    sales_username: str = ""
    sales_name: str = ""
    note: str = ""
    status: RequestStatus
    done_doc_id: str = ""
    done_doc_no: str = ""
    done_at: datetime | None = None
    created_by_name: str = ""
    created_at: datetime | None = None


class CreateRequestItemDTO(BaseDTO):
    kind: RequestKind = RequestKind.PRICE_OC
    oc_no: str = Field(default="", max_length=60)
    item_code: str = Field(default="", max_length=60)
    buyer: str = Field(default="", max_length=200)
    doc_id: str = ""  # costsheet id for "Nhập OC cho phiếu"
    sales_username: str = ""
    note: str = Field(default="", max_length=500)


class CreateRequestsRequest(BaseRequestDTO):
    department: Department
    items: list[CreateRequestItemDTO] = Field(default_factory=list, max_length=500)
    from_report: bool = False  # BR-172 (2026-12-09): sent from the revenue report (messages per row)


class CreateRequestsResponse(BaseResponseDTO):
    email_note: str = ""  # e-mail extension 2026-12-03: "Đã gửi email cho <n> người."
    email_warning: str = ""  # BR-152
    created: list[str] = Field(default_factory=list)
    failed: list[str] = Field(default_factory=list)
    message: str = ""


class RequestListRequest(BaseRequestDTO):
    department: Department | None = None
    status: RequestStatus | None = None
    sales_username: str = ""
    date_from: date | None = None
    date_to: date | None = None


class SalesOptionDTO(BaseDTO):
    username: str
    name: str


class RequestListResponse(BaseResponseDTO):
    department: Department | None = None
    departments: list[Department] = Field(default_factory=list)
    requests: list[SalesRequestDTO] = Field(default_factory=list)
    sales_users: list[SalesOptionDTO] = Field(default_factory=list)


class CloseRequestRequest(BaseRequestDTO):
    request_id: str


class OcFileRequest(BaseRequestDTO):
    department: Department
    file: UploadedFileDTO


class UnmatchedOcDTO(BaseDTO):
    oc_no: str
    item_code: str = ""
    buyer: str = ""
    reason: str = ""
    sales_username: str = ""
    sales_name: str = ""
    open_request: str = ""  # number of a request already waiting for this OC


class OcFileResponse(BaseResponseDTO):
    upload_id: str = ""
    file_name: str = ""
    row_count: int = 0
    skipped_count: int = 0
    matched: list[ReviewItemDTO] = Field(default_factory=list)
    unmatched: list[UnmatchedOcDTO] = Field(default_factory=list)
    sales_users: list[SalesOptionDTO] = Field(default_factory=list)
    message: str = ""


class OcUploadDTO(BaseDTO):
    id: str
    file_name: str
    uploaded_by_name: str = ""
    created_at: datetime | None = None
    row_count: int = 0
    matched_count: int = 0
    unmatched_count: int = 0


class OcUploadsResponse(BaseResponseDTO):
    uploads: list[OcUploadDTO] = Field(default_factory=list)


class OcUploadRequest(BaseRequestDTO):
    department: Department
    upload_id: str = ""  # "" = the latest upload


class BulkReviewRequest(BaseRequestDTO):
    """UC-63: the matched rows of one upload; rows in ``rejected`` (with reason) are rejected, the rest approved."""

    department: Department
    upload_id: str
    rejected: list[ReviewTargetDTO] = Field(default_factory=list, max_length=2000)


class BulkReviewItemsRequest(BaseRequestDTO):
    """UC-57 / UC-58 from the table (2026-12-02): rows ticked "Duyệt" and rows ticked "Từ chối" (with reason)."""

    department: Department
    approve: list[ReviewTargetDTO] = Field(default_factory=list, max_length=2000)
    reject: list[ReviewTargetDTO] = Field(default_factory=list, max_length=2000)
    source: ReviewSource = ReviewSource.LIST


class BulkReviewResponse(BaseResponseDTO):
    email_note: str = ""  # e-mail extension 2026-12-03: "Đã gửi email cho <n> người."
    email_warning: str = ""  # BR-152
    approved: int = 0
    rejected: int = 0
    message: str = ""


class DocReviewRequest(BaseRequestDTO):
    """Screens 2 and 8: the department check of one document."""

    doc_type: ReviewDocType
    doc_id: str


class DocReviewResponse(BaseResponseDTO):
    lines: list[str] = Field(default_factory=list)  # "Nhuộm TCDN – Đã duyệt (tcdn01, 02/12/2026 10:00)"
    by_line: dict[int, str] = Field(default_factory=dict)  # job line -> "Đã duyệt" / "Từ chối" / "Chờ kiểm"


class DocPendingReviewResponse(BaseResponseDTO):
    """UC-100 (2026-12-08): parts of one document waiting for the user's departments (BR-163); empty = no box."""

    items: list[ReviewItemDTO] = Field(default_factory=list)


class ReviewExportRequest(BaseRequestDTO):
    review: ReviewListRequest = Field(default_factory=ReviewListRequest)
    requests: RequestListRequest = Field(default_factory=RequestListRequest)
