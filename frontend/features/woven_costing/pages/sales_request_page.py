"""Screen 10 - Yêu cầu Sales (extension 2026-12-02, UC-60, UC-64): the OCs a dyeing department waits for."""

from datetime import date, timedelta

from backend.core.gateway import gateway
from backend.features.woven_costing import WovenCostingController
from backend.features.woven_costing.dto.department_dto import (
    CloseRequestRequest,
    CreateRequestItemDTO,
    CreateRequestsRequest,
    Department,
    RequestKind,
    RequestListRequest,
    RequestStatus,
    ReviewExportRequest,
    ReviewListRequest,
)
from frontend.features.woven_costing.components.dialogs import confirm_dialog
from frontend.features.woven_costing.components.errors import attempt
from frontend.features.woven_costing.components.flash import set_flash, show_flash, with_mail
from frontend.features.woven_costing.components.i18n import data_table, download_button, empty_state, panel, st
from frontend.features.woven_costing.components.labels import req, required_note
from frontend.features.woven_costing.components.navigation import open_costsheet, open_job
from frontend.features.woven_costing.components.numbers import local_dt
from frontend.features.woven_costing.components.woven_page import WovenPage

DEPARTMENT = "dept.department"  # same choice as Screen 9
ALL = "Tất cả"


class SalesRequestPage(WovenPage):
    title = "Yêu cầu Sales · Sales requests"
    icon = "📨"
    slug = "yeu-cau-sales"
    menu_group = "Ngành · Factory"
    description = "Các OC ngành đang chờ Sales tính giá hoặc nhập OC."

    def render(self) -> None:
        show_flash(self.state)
        feature = gateway.open(WovenCostingController)
        c1, c2, c3 = st.columns(3)
        status = c1.selectbox("Trạng thái", [ALL, *(s.value for s in RequestStatus)], key=self.key("status"))
        today = date.today()
        days = c3.date_input("Ngày tạo", value=(today - timedelta(days=90), today), format="DD/MM/YYYY",
                             key=self.key("days"))  # fmt: skip
        start, end = (days[0], days[1]) if isinstance(days, tuple) and len(days) == 2 else (None, None)
        request = RequestListRequest(department=self.state.get(DEPARTMENT),
                                     status=None if status == ALL else RequestStatus(status), date_from=start,
                                     date_to=end)  # fmt: skip
        data = attempt(lambda: feature.list_sales_requests(request))
        if data is None:
            return
        if data.department is None:
            empty_state("Tài khoản của bạn chưa có vai trò ngành.", "Liên hệ quản trị viên để được cấp vai trò ngành.")
            return
        department = data.department
        if len(data.departments) > 1:
            picked = st.segmented_control("Ngành", [d.value for d in data.departments], default=department.value,
                                          required=True, key=self.key("department"))  # fmt: skip
            if picked and picked != department.value:
                self.state.set(DEPARTMENT, Department(picked))
                st.rerun()
        names = {u.username: u.name for u in data.sales_users}
        sales = c2.selectbox("Sales", [ALL, *names], format_func=lambda u: names.get(u, u), key=self.key("sales"))
        rows = [r for r in data.requests if sales == ALL or r.sales_username == sales]
        picked_rows = data_table(
            [
                {"id": r.id, "Số yêu cầu": r.request_no, "Loại": r.kind.value, "Số OC": r.oc_no,
                 "Mã hàng": r.item_code, "Khách hàng": r.buyer,
                 "Phiếu": f"{r.doc_no} v{r.version}" if r.doc_no else "", "Sales": r.sales_name, "Lời nhắn": r.note,
                 "Trạng thái": r.status.value, "Ngày tạo": local_dt(r.created_at), "Ngày hoàn thiện": local_dt(r.done_at),
                 "Phiếu hoàn thiện": r.done_doc_no}
                for r in rows
            ],
            column_config={
                "Ngày tạo": st.column_config.DatetimeColumn("Ngày tạo", format="DD/MM/YYYY HH:mm"),
                "Ngày hoàn thiện": st.column_config.DatetimeColumn("Ngày hoàn thiện", format="DD/MM/YYYY HH:mm"),
            },
            column_order=["Số yêu cầu", "Loại", "Số OC", "Mã hàng", "Khách hàng", "Phiếu", "Sales", "Lời nhắn",
                          "Trạng thái", "Ngày tạo", "Ngày hoàn thiện", "Phiếu hoàn thiện"],
            selection="single",
            key=self.key("grid"),
            empty_message="Không có yêu cầu nào.",
        )  # fmt: skip
        one = next((r for r in rows if picked_rows and r.id == picked_rows[0]["id"]), None)
        with st.container(horizontal=True, gap="small"):
            create = st.button("Tạo yêu cầu", type="primary", icon=":material/add:", key=self.key("new"))
            open_ = st.button("Mở phiếu", icon=":material/folder_open:", key=self.key("open"),
                              disabled=one is None or not (one.done_doc_id or one.doc_id))  # fmt: skip
            close = st.button("Đóng yêu cầu", icon=":material/close:", key=self.key("close"),
                              disabled=one is None or one.status == RequestStatus.CLOSED)  # fmt: skip
            download_button(
                lambda: feature.export_department(ReviewExportRequest(
                    review=ReviewListRequest(department=department), requests=request)),
                label="Xuất Excel", key=self.key("export"), file_name=f"yeu-cau-sales-{today:%Y%m%d}.xlsx",
            )  # fmt: skip
        if open_ and one is not None:
            doc_id = one.done_doc_id or one.doc_id
            if one.done_doc_no.startswith("GC-"):
                open_job(self, doc_id)
            else:
                open_costsheet(self, doc_id)
        if close and one is not None:
            confirm_dialog(
                self.state, self.key("close_dialog"), "Đóng yêu cầu", f"Đóng yêu cầu {one.request_no}?", "Đóng",
                lambda _: (feature.close_sales_request(CloseRequestRequest(request_id=one.id)).message, ()),
            )  # fmt: skip
        if create or self.state.get("show_form"):
            self.state.set("show_form", True)
            self._form(feature, department, names)

    def _form(self, feature: WovenCostingController, department: Department, names: dict[str, str]) -> None:
        with panel("Tạo yêu cầu", icon="📝"), st.form(self.key("form")):
            required_note()  # BR-174 (2026-12-09)
            c1, c2, c3 = st.columns(3)
            oc = c1.text_input(req("Số OC"), max_chars=60)
            item_code = c2.text_input("Mã hàng", max_chars=60)
            buyer = c3.text_input("Khách hàng", max_chars=200)
            sales = st.selectbox(req("Sales nhận"), list(names), format_func=lambda u: names.get(u, u), index=None,
                                 placeholder="Chọn Sales")  # fmt: skip
            note = st.text_input("Lời nhắn", max_chars=500)
            sent = st.form_submit_button("Gửi yêu cầu", type="primary", icon=":material/send:")
        if not sent:
            return
        item = CreateRequestItemDTO(kind=RequestKind.PRICE_OC, oc_no=oc or "", item_code=item_code or "",
                                    buyer=buyer or "", sales_username=sales or "", note=note or "")  # fmt: skip
        result = attempt(lambda: feature.create_sales_requests(CreateRequestsRequest(department=department,
                                                                                      items=[item])))  # fmt: skip
        if result is None:
            return
        for failed in result.failed:
            st.error(failed, icon="⛔")
        if result.created:
            self.state.pop("show_form")
            set_flash(self.state, *with_mail(result))
            st.rerun()
