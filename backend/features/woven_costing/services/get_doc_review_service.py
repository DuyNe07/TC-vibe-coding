"""Screens 2 and 8 (extension 2026-12-02): line "Kiểm của ngành" of a costsheet / dyeing job order (BR-111)."""

from backend.core.base import BaseService
from backend.features.woven_costing.business.department_review_business import DepartmentReviewBusiness
from backend.features.woven_costing.dto.department_dto import DocReviewRequest, DocReviewResponse
from backend.features.woven_costing.models.department_review import ReviewSources
from backend.features.woven_costing.models.enums import HistoryAction, ReviewDocType
from backend.features.woven_costing.repositories.costsheet_repository import (
    CostsheetHistoryRepository,
    CostsheetRepository,
)
from backend.features.woven_costing.repositories.department_repository import DepartmentReviewRepository
from backend.features.woven_costing.repositories.dyeing_job_repository import DyeingJobRepository

WEAVING_NOT_NEEDED = "Dệt HCM – Không cần (team Dệt)"  # BR-189


class GetDocReviewService(BaseService[DocReviewRequest, DocReviewResponse]):
    def execute(self, request: DocReviewRequest) -> DocReviewResponse:
        business = DepartmentReviewBusiness()
        reviews = DepartmentReviewRepository().of_doc(request.doc_id)
        if request.doc_type == ReviewDocType.COSTSHEET:
            sheet = CostsheetRepository().get(request.doc_id)
            if sheet is None:
                return DocReviewResponse()
            sent = [
                h.created_at
                for h in CostsheetHistoryRepository().of_costsheet(sheet.costsheet_no)
                if h.version == sheet.version and h.action == HistoryAction.SUBMIT
            ]
            submitted = {f"{sheet.costsheet_no}#{sheet.version}": max(sent)} if sent else {}
            items = business.doc_items(sheet, ReviewSources(reviews=reviews, submitted=submitted))
            if business.weaving_not_needed(sheet):  # BR-189: the team Dệt sheet skips the weaving check
                lines = [business.doc_summary(items)] if items else []
                return DocReviewResponse(lines=[*filter(None, lines), WEAVING_NOT_NEEDED])
        else:
            job = DyeingJobRepository().get(request.doc_id)
            if job is None:
                return DocReviewResponse()
            items = business.doc_items(job, ReviewSources(reviews=reviews))
        departments = list(dict.fromkeys(i.department for i in items))  # BR-125: one line per department
        summaries = [business.doc_summary([i for i in items if i.department == d]) for d in departments]
        return DocReviewResponse(
            lines=[s for s in summaries if s],
            by_line={i.line_no: i.status.value for i in items if i.line_no},
        )
