"""4.27..4.29 (extension 2026-12-02): department review of the prices Sales computed ("duyệt giá ngành").

New tables only: the stored costsheets, dyeing job orders and process references keep their format (the app version on
the server reads the same rows)."""

from datetime import datetime
from decimal import Decimal

from pydantic import Field

from backend.core.base import BaseEntity, BaseValueObject
from backend.features.woven_costing.models.costsheet import Costsheet
from backend.features.woven_costing.models.dyeing_job import DyeingJob
from backend.features.woven_costing.models.enums import (
    CostsheetStatus,
    Department,
    RequestKind,
    RequestStatus,
    ReviewDocType,
    ReviewSource,
    ReviewStatus,
)
from backend.features.woven_costing.models.fabric import FabricSpecs
from backend.features.woven_costing.models.process_reference import ProcessRefRow


class DepartmentReview(BaseEntity):
    """4.27 one check of a department on a costsheet version or on one line of a dyeing job order."""

    department: Department
    doc_type: ReviewDocType
    doc_id: str
    doc_no: str
    version: int = 1
    line_no: int = 0  # dyeing job order: 1-based line; costsheet: 0
    oc_no: str = ""
    result: ReviewStatus
    reason: str = Field(default="", max_length=500)
    gaps: list[str] = Field(default_factory=list)
    source: ReviewSource = ReviewSource.LIST
    submitted_at: datetime | None = None  # costsheet: last "Gửi duyệt" when checked (BR-111)
    doc_status: CostsheetStatus | None = None  # status of the document when checked
    fingerprint: str = ""  # dyeing part + OC of the line when checked (BR-111, dyeing job order)
    upload_id: str = ""
    reviewed_by: str = ""
    reviewed_by_name: str = ""


class SalesRequest(BaseEntity):
    """4.28 a department asks a sales person to price an OC or to enter the OC of a costsheet."""

    request_no: str
    department: Department
    kind: RequestKind
    oc_no: str = ""
    item_code: str = ""
    buyer: str = ""
    doc_id: str = ""
    doc_no: str = ""
    version: int = 0
    sales_username: str
    sales_name: str = ""
    note: str = Field(default="", max_length=500)
    status: RequestStatus = RequestStatus.WAITING
    done_doc_id: str = ""
    done_doc_no: str = ""
    done_at: datetime | None = None
    created_by: str = ""
    created_by_name: str = ""


class OcUploadRow(BaseValueObject):
    """One F-11 row."""

    oc_no: str
    item_code: str = ""
    dye_material: str = ""
    color_level: str = ""
    process: str = ""
    process_date: datetime | None = None
    buyer: str = ""


class DepartmentOcUpload(BaseEntity):
    """4.29 one saved F-11 file with its rows."""

    department: Department
    file_name: str
    uploaded_by: str = ""
    uploaded_by_name: str = ""
    row_count: int = 0
    matched_count: int = 0
    unmatched_count: int = 0
    rows: list[OcUploadRow] = Field(default_factory=list)


class OcFileContent(BaseValueObject):
    file_name: str
    rows: list[OcUploadRow] = Field(default_factory=list)
    skipped: int = 0


class PlantProcess(BaseValueObject):
    """BR-114 the real process of an OC given by the department (file OC first, then the plant process file)."""

    oc_no: str = ""
    item_code: str = ""
    dye_material: str = ""
    color_level: str = ""
    process: str = ""
    process_date: datetime | None = None
    source: str = ""

    @property
    def has_data(self) -> bool:
        return bool(self.dye_material or self.color_level or self.process)


class ReviewItem(BaseValueObject):
    """One costsheet version / dyeing job line as a department sees it (UC-56, BR-111, BR-112)."""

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
    stages: list[str] = Field(default_factory=list)  # as shown: "Soaping (362 đ/m)", "Coating ×2 (1.861 đ/m)"
    stage_keys: list[str] = Field(default_factory=list)  # names only, a repeat = one more entry (BR-112)
    features: list[str] = Field(default_factory=list)  # as shown, with the chemical price
    feature_keys: list[str] = Field(default_factory=list)
    outsourcing: list[str] = Field(default_factory=list)  # as shown, with price / loss
    outsourcing_keys: list[str] = Field(default_factory=list)
    dye_cost_per_m: Decimal | None = None
    # 2026-12-02 (after the first try): every dyeing cell Sales typed, for Screen 9 and F-12
    order_meters: Decimal | None = None
    dye_loss_rate: Decimal | None = None  # computed by the app
    special_dye: str = ""
    wr_chemical: str = ""
    blend: str = ""
    extra_cost: str = ""
    width: str = ""  # HCM
    process_loss: str = ""  # HCM, typed by Sales
    special_costs: list[str] = Field(default_factory=list)  # HCM
    info: list[str] = Field(default_factory=list)  # BR-126 weaving: fabric, yarns, Se, size, warping, cone, jobs
    submitted_at: datetime | None = None
    status: ReviewStatus = ReviewStatus.WAITING
    reason: str = ""
    reviewed_by_name: str = ""
    reviewed_at: datetime | None = None
    plant: PlantProcess | None = None
    gaps: list[str] = Field(default_factory=list)
    note: str = ""
    fingerprint: str = ""


class UnmatchedOc(BaseValueObject):
    """UC-61 an OC of the file without a document ready for checking (BR-114) and who should act (BR-118)."""

    oc_no: str
    item_code: str = ""
    buyer: str = ""
    reason: str = ""
    sales_username: str = ""
    sales_name: str = ""
    open_request: str = ""


class OcFileMatch(BaseValueObject):
    """UC-61 / UC-62 result: the items of the file's OCs (file order) and the OCs without one."""

    matched: list[ReviewItem] = Field(default_factory=list)
    unmatched: list[UnmatchedOc] = Field(default_factory=list)


class ReviewSources(BaseValueObject):
    """Everything a department's list is computed from (loaded once per request)."""

    sheets: list[Costsheet] = Field(default_factory=list)
    jobs: list[DyeingJob] = Field(default_factory=list)
    reviews: list[DepartmentReview] = Field(default_factory=list)
    submitted: dict[str, datetime] = Field(default_factory=dict)  # "<costsheet_no>#<version>" -> last "Gửi duyệt"
    uploads: list[DepartmentOcUpload] = Field(default_factory=list)  # latest first
    plant_rows: list[ProcessRefRow] = Field(default_factory=list)  # rows of the plant process file in use (F-10)
    standard: dict[str, dict[str, str]] = Field(default_factory=dict)  # norm set code -> material -> standard chain
    stage_options: dict[str, list[str]] = Field(default_factory=dict)  # norm set code -> TCDN stages with own norm
    fabrics: dict[str, FabricSpecs] = Field(
        default_factory=dict
    )  # BR-126 b: tcfno and "tcfno|source" -> specs of the fabric data today
