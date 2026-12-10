"""Screen 15 - Yêu cầu báo giá (phase 2, 2026-12-03, UC-88, BR-144, BR-145): the requests of Sales to the TCDN plant."""

from backend.core.gateway import gateway
from backend.features.woven_costing import WovenCostingController
from backend.features.woven_costing.dto.quote_dto import (
    QuoteKind,
    QuoteRequestKind,
    QuoteRequestListRequest,
    QuoteRequestStatus,
    QuoteTarget,
    RequestAction,
    ReviewDocType,
    UpdateQuoteRequestRequest,
)
from frontend.features.woven_costing.components.dialogs import confirm_dialog
from frontend.features.woven_costing.components.errors import attempt
from frontend.features.woven_costing.components.flash import set_flash, show_flash, with_mail
from frontend.features.woven_costing.components.i18n import data_table, st, stat_row
from frontend.features.woven_costing.components.labels import req, required_note
from frontend.features.woven_costing.components.navigation import open_costsheet, open_job
from frontend.features.woven_costing.components.numbers import local_dt
from frontend.features.woven_costing.components.woven_page import WovenPage
from frontend.features.woven_costing.pages.chemical_quote_page import ChemicalQuotePage
from frontend.features.woven_costing.pages.item_quote_page import ItemQuotePage

ALL = "Tất cả"
PREFILL = "quote.prefill"
OPEN_STATUSES = (QuoteRequestStatus.NEW, QuoteRequestStatus.WORKING, QuoteRequestStatus.WAITING)


class QuoteRequestPage(WovenPage):
    title = "Yêu cầu báo giá · Quote requests"
    icon = "📬"
    slug = "yeu-cau-bao-gia"
    menu_group = "Báo giá TCDN · TCDN quotes"
    description = "Các yêu cầu báo giá Sales gửi ngành Nhuộm TCDN: nhận làm, lập báo giá, dùng giá có sẵn hoặc từ chối."

    def render(self) -> None:
        show_flash(self.state)
        feature = gateway.open(WovenCostingController)
        c1, c2, c3 = st.columns(3)
        status = c1.selectbox("Trạng thái", [ALL, *(s.value for s in QuoteRequestStatus)], key=self.key("status"))
        kind = c2.selectbox("Loại", [ALL, *(k.value for k in QuoteRequestKind)], key=self.key("kind"))
        sales = c3.text_input("Sales", key=self.key("sales"))
        data = attempt(lambda: feature.list_quote_requests(QuoteRequestListRequest(
            status=None if status == ALL else QuoteRequestStatus(status),
            kind=None if kind == ALL else QuoteRequestKind(kind), sales=sales or "")))  # fmt: skip
        if data is None:
            return
        stat_row([(s.value, data.counts.get(s.value, 0)) for s in OPEN_STATUSES])
        picked = data_table(
            [{"id": r.id, "Số": r.request_no, "Loại": r.kind.value, "Phiếu": f"{r.doc_no}"
              + (f" dòng {r.line_no + 1}" if r.line_no is not None else ""), "Sales": r.created_by_name,
              "Mã vải": r.tcfno, "Tên SY": r.sy_item, "Khách hàng": r.customer_name, "Dòng cần giá": r.target,
              "Quy trình": r.process, "Số mét": r.quantity_m, "Lời nhắn": r.sales_note, "Trạng thái": r.status.value,
              "Người nhận": r.assignee_name, "Mã đã trả lời": r.answer_code, "Lý do từ chối": r.reject_reason,
              "Ngày": local_dt(r.created_at)} for r in data.rows],
            selection="single", key=self.key("grid"), column_order=[
                "Số", "Loại", "Phiếu", "Sales", "Mã vải", "Tên SY", "Khách hàng", "Dòng cần giá", "Quy trình", "Số mét",
                "Lời nhắn", "Trạng thái", "Người nhận", "Mã đã trả lời", "Lý do từ chối", "Ngày"],
            column_config={"Ngày": st.column_config.DatetimeColumn(format="DD/MM/YYYY HH:mm"),
                           "Số mét": st.column_config.NumberColumn(format="localized")},
            empty_message="Không có yêu cầu báo giá.",
        )  # fmt: skip
        one = next((r for r in data.rows if picked and r.id == picked[0]["id"]), None)
        is_open = one is not None and one.status in OPEN_STATUSES
        with st.container(horizontal=True, gap="small"):
            take = st.button("Nhận làm", icon=":material/assignment_ind:", key=self.key("take"),
                             disabled=one is None or one.status != QuoteRequestStatus.NEW or not data.can_answer)  # fmt: skip
            make = st.button("Lập báo giá", type="primary", icon=":material/edit_note:", key=self.key("make"),
                             disabled=not is_open or not data.can_answer)  # fmt: skip
            reuse = st.button("Dùng giá có sẵn", icon=":material/price_check:", key=self.key("reuse"),
                              disabled=not is_open or not data.can_answer)  # fmt: skip
            reject = st.button("Từ chối", icon=":material/block:", key=self.key("reject"),
                               disabled=not is_open or not data.can_answer)  # fmt: skip
            open_doc = st.button("Mở phiếu", icon=":material/folder_open:", key=self.key("open"), disabled=one is None)
        if one is None:
            return
        if take:
            self._update(feature, UpdateQuoteRequestRequest(request_id=one.id, action=RequestAction.TAKE))
        if make:
            target = QuoteTarget.ITEM if one.kind == QuoteRequestKind.PROCESS else QuoteTarget.CHEMICAL
            self.state.set(PREFILL, {"target": target.value, "kind": (one.quote_kind or QuoteKind.COATING).value,
                                     "customer": one.customer_name, "sy": one.sy_item, "tcfno": one.tcfno,
                                     "treatment": one.treatment, "process": one.process, "color": one.color,
                                     "request_no": one.request_no})  # fmt: skip
            self.go_to(ItemQuotePage if target == QuoteTarget.ITEM else ChemicalQuotePage)
        if reuse or self.state.get("qr.reuse") == one.id:
            self.state.set("qr.reuse", one.id)
            code = st.text_input(req("Mã báo giá đã duyệt (ví dụ CT-390, hoặc số BGMH-…)"), key=self.key("code"))
            required_note()  # BR-174 (2026-12-09)
            if st.button(
                "Trả lời bằng mã này", type="primary", disabled=not (code or "").strip(), key=self.key("reuse_go")
            ):
                self.state.pop("qr.reuse")
                self._update(feature, UpdateQuoteRequestRequest(request_id=one.id, action=RequestAction.USE_EXISTING,
                                                                code=(code or "").strip().upper()))  # fmt: skip
        if reject:
            confirm_dialog(
                self.state, self.key("reject_dialog"), "Từ chối yêu cầu", f"Từ chối yêu cầu {one.request_no}?", "Từ chối",
                lambda reason: with_mail(feature.update_quote_request(UpdateQuoteRequestRequest(
                    request_id=one.id, action=RequestAction.REJECT, reason=reason or ""))),
                reason_label="Lý do từ chối",
            )  # fmt: skip
        if open_doc:
            if one.doc_type == ReviewDocType.JOB:
                open_job(self, one.doc_id)
            else:
                open_costsheet(self, one.doc_id)

    def _update(self, feature: WovenCostingController, request: UpdateQuoteRequestRequest) -> None:
        answer = attempt(lambda: feature.update_quote_request(request))
        if answer is not None:
            set_flash(self.state, *with_mail(answer))
            st.rerun()
