"""Loads what a department's list is computed from (extension 2026-12-02, UC-56..UC-64): one place for the services."""

from collections.abc import Callable, Iterable, Sequence
from datetime import UTC, datetime

from backend.core.base import exclusive_on
from backend.features.woven_costing.models.costsheet import Costsheet, CostsheetHistory
from backend.features.woven_costing.models.department_review import DepartmentReview, ReviewSources, SalesRequest
from backend.features.woven_costing.models.dyeing_job import DyeingJob
from backend.features.woven_costing.models.enums import (
    CostsheetStatus,
    Department,
    HistoryAction,
    RequestStatus,
    ReviewDocType,
)
from backend.features.woven_costing.models.fabric import FabricSpecs
from backend.features.woven_costing.models.fabric_source import FabricSet
from backend.features.woven_costing.models.norm_set import NormSet
from backend.features.woven_costing.models.process_reference import ProcessRefRow
from backend.features.woven_costing.repositories.costsheet_repository import (
    CostsheetHistoryRepository,
    CostsheetRepository,
)
from backend.features.woven_costing.repositories.department_repository import (
    DepartmentOcUploadRepository,
    DepartmentReviewRepository,
    SalesRequestRepository,
)
from backend.features.woven_costing.repositories.dyeing_job_repository import DyeingJobRepository
from backend.features.woven_costing.repositories.fabric_repository import load_fabric_set, load_fabric_sets
from backend.features.woven_costing.repositories.norm_repository import NormSetRepository
from backend.features.woven_costing.repositories.process_ref_repository import (
    ProcessRefRowRepository,
    ProcessRefUploadRepository,
)

GONE = (CostsheetStatus.HUY, CostsheetStatus.DA_THAY_THE)


def live_costsheets() -> list[Costsheet]:
    return [s for s in CostsheetRepository().list_all() if s.status not in GONE]


def reference_rows() -> list[ProcessRefRow]:
    """BR-107 (2026-12-02): rows of the plant process file in use + the rows with an item code and a process of the
    OC files of the TCDN dyeing department (kept in their own table, read here as process rows)."""
    current = ProcessRefUploadRepository().current()
    rows = ProcessRefRowRepository().of_upload(current.id) if current is not None else []
    for upload in DepartmentOcUploadRepository().of_department(Department.TCDN):
        rows += [
            ProcessRefRow(upload_id=upload.id, sheet="File OC", process_date=r.process_date, buyer=r.buyer,
                          oc_no=r.oc_no, article=r.item_code, color_level=r.color_level, process=r.process)
            for r in upload.rows
            if r.item_code and r.process
        ]  # fmt: skip
    return rows


def save_review(review: DepartmentReview, return_reason: str = "", by: str = "", by_name: str = "") -> DepartmentReview:
    """UC-57 / UC-58 writes: the check (4.27); a reject of a document waiting for approval returns it to sales with the
    department's reason (BR-113, history "Trả lại"); requests fulfilled by this document are closed (BR-115)."""
    saved = DepartmentReviewRepository().add(review)
    if return_reason:
        if review.doc_type == ReviewDocType.COSTSHEET:
            sheets = CostsheetRepository()
            sheet = sheets.get(review.doc_id)
            if sheet is not None and sheet.status == CostsheetStatus.CHO_DUYET:
                sheets.update(
                    sheet.model_copy(update={"status": CostsheetStatus.TRA_LAI, "return_reason": return_reason})
                )
                CostsheetHistoryRepository().add(
                    CostsheetHistory(costsheet_no=sheet.costsheet_no, version=sheet.version,
                                     action=HistoryAction.RETURN, by=by, by_name=by_name, comment=return_reason)
                )  # fmt: skip
        else:
            jobs = DyeingJobRepository()
            job = jobs.get(review.doc_id)
            if job is not None and job.status == CostsheetStatus.CHO_DUYET:
                jobs.update(job.model_copy(update={"status": CostsheetStatus.TRA_LAI, "return_reason": return_reason}))
    requests = SalesRequestRepository()
    for request in requests.find_by(done_doc_id=review.doc_id):
        if request.status == RequestStatus.DONE and request.department == review.department:
            requests.update(request.model_copy(update={"status": RequestStatus.CLOSED}))
    return saved


def refresh_requests(
    sheets: Sequence[Costsheet],
    jobs: Sequence[DyeingJob],
    completion: Callable[[SalesRequest, Sequence[Costsheet], Sequence[DyeingJob]], tuple[str, str]],
) -> list[SalesRequest]:
    """BR-115: requests still waiting whose document now exists become "Sales đã hoàn thiện" (stored); latest first."""
    repository = SalesRequestRepository()
    rows = repository.latest_first()
    if not any(r.status == RequestStatus.WAITING and completion(r, sheets, jobs)[0] for r in rows):
        return rows
    with exclusive_on(SalesRequestRepository):  # two people open the list at the same moment, on two replicas
        for request in repository.latest_first():
            if request.status == RequestStatus.WAITING:
                doc_id, doc_no = completion(request, sheets, jobs)
                if doc_id:
                    repository.update(request.model_copy(update={
                        "status": RequestStatus.DONE, "done_doc_id": doc_id, "done_doc_no": doc_no, "done_at": datetime.now(UTC),
                    }))  # fmt: skip
    return repository.latest_first()


def load_review_sources(department: Department) -> tuple[ReviewSources, list[NormSet]]:
    """Costsheets, dyeing job orders, reviews, last "Gửi duyệt", OC files and the plant process file in use, plus the
    norm sets the documents use (their standard chains are read by the business layer)."""
    sheets = live_costsheets()
    jobs = [j for j in DyeingJobRepository().list_all() if j.status not in GONE]
    submitted = {}
    for history in CostsheetHistoryRepository().list_all():
        if history.action != HistoryAction.SUBMIT:
            continue
        key = f"{history.costsheet_no}#{history.version}"
        if key not in submitted or history.created_at > submitted[key]:
            submitted[key] = history.created_at
    plant_rows = []
    if department == Department.TCDN:
        current = ProcessRefUploadRepository().current()
        plant_rows = ProcessRefRowRepository().of_upload(current.id) if current is not None else []
    codes = {s.norm_set_code for s in sheets} | {j.norm_set_code for j in jobs}
    norm_sets = [n for n in NormSetRepository().list_with_seed() if n.norm_set_code in codes]
    sources = ReviewSources(
        sheets=sheets,
        jobs=jobs,
        reviews=DepartmentReviewRepository().of_department(department),
        submitted=submitted,
        uploads=DepartmentOcUploadRepository().of_department(department),
        plant_rows=plant_rows,
        fabrics=(  # BR-126 b: the weaving department compares the specs with the fabric data today
            _specs_by_source(load_fabric_sets().values()) if department == Department.WEAVING_HCM else {}
        ),
    )
    return sources, norm_sets


def _specs_by_source(sets: Iterable[FabricSet]) -> dict[str, FabricSpecs]:
    """BR-126 b: specs by code, and by "code|source" since both sources are kept (2026-12-30)."""
    found: dict[str, FabricSpecs] = {}
    for fabrics in sets:
        code = fabrics.base.tcfno
        found[code] = fabrics.base.specs
        found |= {f"{code}|{row.source}": row.specs for row in fabrics.sources}
    return found


def load_doc_review_sources(
    department: Department, doc_type: ReviewDocType, doc_id: str
) -> tuple[ReviewSources, list[NormSet]]:
    """UC-100 (2026-12-08): like ``load_review_sources`` but only for one costsheet / dyeing job order (the department
    box on Screens 2 and 8), so opening a document does not read every document."""
    sheets, jobs, submitted = [], [], {}
    if doc_type == ReviewDocType.COSTSHEET:
        sheet = CostsheetRepository().get(doc_id)
        if sheet is not None and sheet.status not in GONE:
            sheets = [sheet]
            sent = [
                h.created_at
                for h in CostsheetHistoryRepository().of_costsheet(sheet.costsheet_no)
                if h.version == sheet.version and h.action == HistoryAction.SUBMIT
            ]
            if sent:
                submitted[f"{sheet.costsheet_no}#{sheet.version}"] = max(sent)
    else:
        job = DyeingJobRepository().get(doc_id)
        if job is not None and job.status not in GONE:
            jobs = [job]
    plant_rows = []
    if department == Department.TCDN:
        current = ProcessRefUploadRepository().current()
        plant_rows = ProcessRefRowRepository().of_upload(current.id) if current is not None else []
    codes = {s.norm_set_code for s in sheets} | {j.norm_set_code for j in jobs}
    norm_sets = [n for n in NormSetRepository().list_with_seed() if n.norm_set_code in codes] if codes else []
    reviews = [r for r in DepartmentReviewRepository().of_doc(doc_id) if r.department == department]
    fabrics = {}
    if department == Department.WEAVING_HCM:
        fabrics = _specs_by_source(f for s in sheets if (f := load_fabric_set(s.tcfno)) is not None)
    sources = ReviewSources(
        sheets=sheets, jobs=jobs, reviews=reviews, submitted=submitted,
        uploads=DepartmentOcUploadRepository().of_department(department), plant_rows=plant_rows, fabrics=fabrics,
    )  # fmt: skip
    return sources, norm_sets
