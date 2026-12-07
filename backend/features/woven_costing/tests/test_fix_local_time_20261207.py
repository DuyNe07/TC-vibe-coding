"""Fix 2026-12-07 (2): times written as text / into Excel by the backend were in world time (UTC), 7 hours early.

Costsheet screen: "Kiểm của ngành: Nhuộm TCDN – Đã duyệt (…, 07/12/2026 03:23)" for an approval made at 10:23 (Viet
Nam). The same for the Excel files of Duyệt giá ngành (F-12) and Danh sách costsheet (column "Ngày duyệt")."""

from datetime import UTC, datetime

from backend.features.woven_costing.builders.department_builders import _naive
from backend.features.woven_costing.business.department_review_business import DepartmentReviewBusiness
from backend.features.woven_costing.models.department_review import ReviewItem
from backend.features.woven_costing.models.enums import CostsheetStatus, Department, ReviewDocType, ReviewStatus

AT = datetime(2026, 12, 7, 3, 23, tzinfo=UTC)
LOCAL = AT.astimezone().replace(tzinfo=None)  # the clock of the machine running the app


def test_department_line_shows_the_local_time() -> None:
    item = ReviewItem(
        department=Department.TCDN, doc_type=ReviewDocType.COSTSHEET, doc_id="x", doc_no="CS-TOYO-2026-00014",
        doc_status=CostsheetStatus.DA_DUYET, status=ReviewStatus.APPROVED, reviewed_by_name="Xuân", reviewed_at=AT,
    )  # fmt: skip
    assert DepartmentReviewBusiness.doc_summary([item]) == f"Nhuộm TCDN – Đã duyệt (Xuân, {LOCAL:%d/%m/%Y %H:%M})"


def test_excel_times_are_local() -> None:
    assert _naive(AT) == LOCAL
    assert _naive(None) is None
