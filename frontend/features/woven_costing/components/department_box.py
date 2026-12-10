"""UC-100 (extension 2026-12-08, BR-162, BR-163): box "Duyệt giá ngành <ngành>" on Screens 2 and 8 when the document
(or a dyeing job line) waits for the department of the person looking at it, and the way Screen 9 opens a document."""

from backend.features.woven_costing import WovenCostingController
from backend.features.woven_costing.dto.department_dto import (
    DocReviewRequest,
    ReviewActionRequest,
    ReviewDocType,
    ReviewItemDTO,
    ReviewSource,
    ReviewTargetDTO,
)
from frontend.core.base_page import BasePage
from frontend.features.woven_costing.components.errors import attempt
from frontend.features.woven_costing.components.flash import set_flash, with_mail
from frontend.features.woven_costing.components.i18n import st

FROM_REVIEW = "dept.opened"  # (doc_id, line_no) opened with the "Mở" column of Screen 9 (BR-162)


def opened_from_review(page: BasePage, doc_id: str) -> int | None:
    """The job line (0 for a costsheet) the document was opened on from Screen 9; None = opened another way."""
    opened = page.state.get(FROM_REVIEW)
    return opened[1] if opened is not None and opened[0] == doc_id else None


def _label(item: ReviewItemDTO) -> str:
    if item.doc_type == ReviewDocType.COSTSHEET:
        return f"{item.doc_no} v{item.version}"
    return f"Dòng {item.line_no}: {item.item_code}".strip()


def department_box(page: BasePage, feature: WovenCostingController, doc_type: ReviewDocType, doc_id: str) -> None:
    """BR-163: nothing when no part of the document waits for the user's departments (Sales, other departments)."""
    items = feature.get_doc_pending_reviews(DocReviewRequest(doc_type=doc_type, doc_id=doc_id)).items
    line = opened_from_review(page, doc_id)
    if not items:
        if line is not None:
            back = st.button("Quay lại danh sách duyệt", icon=":material/arrow_back:", key=page.key("dept.back"))
            if back:
                _back(page)
        return
    for department in dict.fromkeys(i.department for i in items):
        mine = [i for i in items if i.department == department]
        with st.container(border=True):
            st.markdown(f"**🔎 Duyệt giá ngành {department.value}**")
            item = mine[0]
            if doc_type == ReviewDocType.JOB and len(mine) > 1:
                labels = [_label(i) for i in mine]
                start = next((n for n, i in enumerate(mine) if i.line_no == line), 0)
                picked = st.selectbox("Dòng mã hàng chờ kiểm", labels, index=start,
                                      key=page.key(f"dept.line.{department.name}"))  # fmt: skip
                item = mine[labels.index(picked)]
            elif doc_type == ReviewDocType.JOB:
                st.caption(_label(item))
            if item.gaps:
                st.warning("Chỗ lệch: " + "; ".join(item.gaps), icon="⚠️")
            elif item.note:
                st.caption(item.note)
            reason = st.text_input("Lý do (khi từ chối)", max_chars=500,
                                   key=page.key(f"dept.reason.{department.name}.{item.line_no}"))  # fmt: skip
            with st.container(horizontal=True, gap="small"):
                approve = st.button("Duyệt", type="primary", icon=":material/check:",
                                    key=page.key(f"dept.approve.{department.name}"))  # fmt: skip
                reject = st.button("Từ chối", icon=":material/block:", key=page.key(f"dept.reject.{department.name}"))
                back = line is not None and st.button("Quay lại danh sách duyệt", icon=":material/arrow_back:",
                                                      key=page.key(f"dept.back.{department.name}"))  # fmt: skip
            if approve or reject:
                target = ReviewTargetDTO(doc_type=item.doc_type, doc_id=item.doc_id, line_no=item.line_no,
                                         reason=(reason or "").strip())  # fmt: skip
                action = ReviewActionRequest(department=department, target=target, approve=bool(approve),
                                             source=ReviewSource.LIST)  # fmt: skip
                done = attempt(lambda action=action: feature.review_document(action))
                if done is not None:
                    set_flash(page.state, *with_mail(done))
                    if line is not None:
                        _back(page)
                    st.rerun()
            if back:
                _back(page)


def _back(page: BasePage) -> None:
    from frontend.features.woven_costing.pages.department_review_page import DepartmentReviewPage

    page.state.pop(FROM_REVIEW)
    page.go_to(DepartmentReviewPage)
