"""Screen 9 - Duyệt giá ngành (extension 2026-12-02): a dyeing department checks the prices Sales computed.

UC-56 list, UC-57 / UC-58 approve / reject one document, UC-59 search an OC, UC-60 ask a sales person, UC-61..UC-63 the
OC file with bulk approval, F-12 export."""

from datetime import date, timedelta
from typing import Any

from backend.core.base import EmptyRequest
from backend.core.gateway import gateway
from backend.features.woven_costing import WovenCostingController
from backend.features.woven_costing.dto.department_dto import (
    BulkReviewItemsRequest,
    BulkReviewRequest,
    CreateRequestItemDTO,
    CreateRequestsRequest,
    Department,
    OcFileRequest,
    OcFileResponse,
    OcSearchRequest,
    OcUploadRequest,
    RequestKind,
    ReviewDocType,
    ReviewExportRequest,
    ReviewItemDTO,
    ReviewListRequest,
    ReviewListResponse,
    ReviewSource,
    ReviewStatus,
    ReviewTargetDTO,
    SalesOptionDTO,
)
from frontend.features.woven_costing.components.department_box import FROM_REVIEW
from frontend.features.woven_costing.components.dialogs import confirm_dialog
from frontend.features.woven_costing.components.errors import attempt
from frontend.features.woven_costing.components.flash import set_flash, show_flash, with_mail
from frontend.features.woven_costing.components.i18n import (
    data_table,
    download_button,
    editable_table,
    empty_state,
    file_upload,
    format_number,
    panel,
    st,
    stat_row,
)
from frontend.features.woven_costing.components.navigation import open_costsheet, open_job
from frontend.features.woven_costing.components.numbers import local_dt
from frontend.features.woven_costing.components.woven_page import WovenPage

DEPARTMENT = "dept.department"
SEARCH = "dept.search"  # (oc, OcSearchResponse) of the last search
PREVIEW = "dept.preview"  # (file name, OcFileResponse) of the OC file being checked
UPLOAD = "dept.upload"  # id of the saved upload shown under "Từ file OC"
IDX = "_i"
GAP_COLUMN = "Chỗ lệch"
REJECT = "Từ chối"
REASON = "Lý do từ chối"
SEND = "Gửi"
SALES = "Sales nhận"
OPEN = "Mở"  # BR-162 (2026-12-08)
OPEN_REV = "dept.open_rev"


def _label(item: ReviewItemDTO) -> str:
    if item.doc_type == ReviewDocType.COSTSHEET:
        return f"{item.doc_no} v{item.version}"
    return f"{item.doc_no} dòng {item.line_no}"


def _row(item: ReviewItemDTO) -> dict[str, Any]:
    return {
        "Loại": item.doc_type.value,
        "Số phiếu": item.doc_no,
        "Phiên bản / Dòng": f"v{item.version}" if item.doc_type == ReviewDocType.COSTSHEET else f"dòng {item.line_no}",
        "Số OC": item.oc_no,
        "Sales": item.sales_name,
        "Khách hàng": item.customer_name,
        "Mã vải / mã hàng": item.item_code,
        "Nguyên liệu": item.dye_material,
        "Cấp màu": item.color_level,
        "Công đoạn Sales nhập": ", ".join(item.stages),
        "Ngày gửi duyệt": local_dt(item.submitted_at),
        "TT phiếu": item.doc_status.value,
        "TT ngành": item.status.value,
        GAP_COLUMN: ("⚠️ " + "; ".join(item.gaps)) if item.gaps else item.note,
        "Lý do": item.reason,
    }


ROW_CONFIG = {
    "Ngày gửi duyệt": st.column_config.DatetimeColumn("Ngày gửi duyệt", format="DD/MM/YYYY HH:mm"),
    GAP_COLUMN: st.column_config.TextColumn(GAP_COLUMN, width="large"),
}


WEAVING_GROUPS = (  # BR-126 info line prefix -> column of the review table
    ("Mã vải:", "Mã vải"), ("⚠️ Sales đã sửa", "Mã vải"), ("Sợi ", "Sợi"), ("Se ", "Se"), ("Hồ:", "Hồ"),
    ("Mắc phân băng:", "Mắc phân băng"), ("Cone:", "Cone"), ("Gia công:", "Gia công"), ("Hệ số số lượng:", "Hệ số SL"),
)  # fmt: skip
APPROVE = "Duyệt"
MONEY = st.column_config.NumberColumn(format="localized")


def _weaving_columns(item: ReviewItemDTO) -> dict[str, Any]:
    columns: dict[str, list[str]] = {name: [] for _, name in WEAVING_GROUPS}
    for line in item.info:
        prefix, name = next(((p, n) for p, n in WEAVING_GROUPS if line.startswith(p)), ("", "Mã vải"))
        text = line[len(prefix) :].strip() if prefix.endswith(":") else line
        columns[name].append(text)
    row: dict[str, Any] = {name: "; ".join(values) for name, values in columns.items()}
    row["Các bước tính giá"] = ", ".join(item.stages)
    row["Chi phí dệt (đ/m)"] = item.dye_cost_per_m
    return row


def _dyeing_columns(item: ReviewItemDTO) -> dict[str, Any]:
    return {
        "Nguyên liệu": item.dye_material, "Cấp màu": item.color_level, "Tỷ trọng màu": item.blend,
        "Khổ / tiêu hao (HCM)": " · ".join(x for x in (item.width, item.process_loss) if x),
        "Quy trình chuẩn": item.standard_process, "Công đoạn ngoài quy trình": ", ".join(item.stages),
        "Tính năng đặc biệt": ", ".join(item.features), "Phẩm nhuộm đặc biệt": item.special_dye,
        "Hóa chất WR": item.wr_chemical, "Chi phí đặc biệt": ", ".join(item.special_costs),
        "Chi phí phát sinh": item.extra_cost, "Gia công ngoài": ", ".join(item.outsourcing),
        "Chi phí nhuộm (đ/m)": item.dye_cost_per_m,
    }  # fmt: skip


def _wide_row(item: ReviewItemDTO) -> dict[str, Any]:
    """2026-12-02 (user choice a): every detail of the document in one row of the review table."""
    row: dict[str, Any] = {
        "Loại": item.doc_type.value, "Số phiếu": item.doc_no,
        "Phiên bản / Dòng": f"v{item.version}" if item.doc_type == ReviewDocType.COSTSHEET else f"dòng {item.line_no}",
        "Số OC": item.oc_no, "Sales": item.sales_name, "Khách hàng": item.customer_name,
        "Mã vải / mã hàng": item.item_code, "Số lượng (m)": item.order_meters,
    }  # fmt: skip
    row |= _weaving_columns(item) if item.department == Department.WEAVING_HCM else _dyeing_columns(item)
    plant = item.plant
    row["Quy trình thật"] = (
        " · ".join(x for x in (plant.dye_material, plant.color_level, plant.process) if x) if plant else ""
    )
    row[GAP_COLUMN] = ("⚠️ " + "; ".join(item.gaps)) if item.gaps else item.note
    row |= {"Ngày gửi duyệt": local_dt(item.submitted_at), "TT phiếu": item.doc_status.value, "TT ngành": item.status.value,
            "Lý do đã ghi": item.reason, "Người kiểm": item.reviewed_by_name}  # fmt: skip
    return row


def _sales_label(option: SalesOptionDTO) -> str:
    return f"{option.name} ({option.username})"


class DepartmentReviewPage(WovenPage):
    title = "Duyệt giá ngành · Factory price review"
    icon = "🔎"
    slug = "duyet-gia-nganh"
    menu_group = "Ngành · Factory"
    description = "Ngành nhuộm kiểm giá Sales đã tính: so với quy trình thật của OC, duyệt hoặc từ chối."

    def render(self) -> None:
        show_flash(self.state)
        feature = gateway.open(WovenCostingController)
        chosen = self.state.get(DEPARTMENT)
        filters = self._filters()
        data = attempt(lambda: feature.list_department_reviews(ReviewListRequest(department=chosen, **filters)))
        if data is None:
            return
        if not data.departments or data.department is None:
            empty_state("Tài khoản của bạn chưa có vai trò ngành.", "Liên hệ quản trị viên để được cấp vai trò ngành.")
            return
        department = data.department
        if len(data.departments) > 1:
            picked = st.segmented_control(
                "Ngành", [d.value for d in data.departments], default=department.value, required=True,
                key=self.key("department"),
            )  # fmt: skip
            if picked and picked != department.value:
                self.state.set(DEPARTMENT, Department(picked))
                st.rerun()
        stat_row([
            ("Chờ kiểm", format_number(data.waiting_count)),
            ("Từ chối", format_number(data.rejected_count)),
            ("Yêu cầu Sales đã hoàn thiện", format_number(data.done_request_count)),
        ])  # fmt: skip
        self._search(feature, department)
        waiting, checked, from_file = st.tabs(["Chờ kiểm", "Đã kiểm", "Từ file OC"], key=self.key("tabs"),
                                              on_change="rerun")  # fmt: skip
        with waiting:
            self._list(feature, department, data, waiting=True)
        with checked:
            self._list(feature, department, data, waiting=False)
        with from_file:
            self._file(feature, department)
        download_button(
            lambda: feature.export_department(ReviewExportRequest(review=ReviewListRequest(department=department,
                                                                                            **filters))),
            label="Xuất Excel", key=self.key("export"), file_name=f"kiem-nganh-{date.today():%Y%m%d}.xlsx",
        )  # fmt: skip

    # ---- filters (UC-56) -------------------------------------------------------------------------------------------
    def _filters(self) -> dict[str, Any]:
        with st.expander("Bộ lọc", icon=":material/filter_list:"):  # fix 2026-12-07: no key (grey copies)
            c1, c2, c3 = st.columns(3)
            keyword = c1.text_input("Từ khóa (số phiếu, mã vải, OC)", max_chars=100, key=self.key("keyword"))
            customer = c2.text_input("Khách hàng", max_chars=200, key=self.key("customer"))
            sales = c3.text_input("Sales (tên đăng nhập)", max_chars=60, key=self.key("sales"))
            today = date.today()
            days = st.date_input("Ngày gửi duyệt", value=(today - timedelta(days=90), today), format="DD/MM/YYYY",
                                 key=self.key("days"))  # fmt: skip
        start, end = (days[0], days[1]) if isinstance(days, tuple) and len(days) == 2 else (None, None)
        return {"keyword": keyword or "", "customer_name": customer or "", "sales_username": sales or "",
                "date_from": start, "date_to": end}  # fmt: skip

    # ---- UC-59 search an OC --------------------------------------------------------------------------------------------
    def _search(self, feature: WovenCostingController, department: Department) -> None:
        with st.container(horizontal=True, gap="small", vertical_alignment="bottom"):
            oc = st.text_input("Số OC", max_chars=60, key=self.key("oc"), placeholder="KDV20-SX-LO-1225-6999.1")
            go = st.button("Tìm", icon=":material/search:", key=self.key("find"), disabled=not (oc or "").strip())
        if go:
            found = attempt(lambda: feature.search_oc(OcSearchRequest(department=department, oc_no=oc.strip())))
            if found is not None:
                self.state.set(SEARCH, (oc.strip(), found))
        last = self.state.get(SEARCH)
        if last is None:
            return
        oc_no, found = last
        with panel(f"Kết quả tìm OC {oc_no}", icon="🔍"):
            if found.items:
                st.success(found.message, icon="✅")
                self._review_table(feature, department, list(found.items), f"search.{oc_no}", ReviewSource.SEARCH)
            else:
                st.info(found.message, icon="ℹ️")
                if found.can_request:
                    self._request_form(feature, department, oc_no, found.sales_username, found.sales_name)
            if st.button("Đóng kết quả", key=self.key("close_search")):
                self.state.pop(SEARCH)
                st.rerun()

    def _request_form(self, feature: WovenCostingController, department: Department, oc_no: str, username: str,
                      name: str) -> None:  # fmt: skip
        with st.form(self.key(f"request.{oc_no}"), border=False):
            c1, c2, c3 = st.columns(3)
            item_code = c1.text_input("Mã hàng", max_chars=60)
            buyer = c2.text_input("Khách hàng", max_chars=200)
            sales = c3.text_input("Sales nhận (tên đăng nhập)", value=username, max_chars=60,
                                  help=f"Gợi ý: {name}" if name else "Sales lập phiếu gần nhất cho khách hàng này.")  # fmt: skip
            note = st.text_input("Lời nhắn", max_chars=500)
            sent = st.form_submit_button("Yêu cầu Sales tính giá", type="primary", icon=":material/send:")
        if sent:
            item = CreateRequestItemDTO(kind=RequestKind.PRICE_OC, oc_no=oc_no, item_code=item_code or "",
                                        buyer=buyer or "", sales_username=(sales or "").strip(), note=note or "")  # fmt: skip
            self._send(feature, department, [item])

    def _send(self, feature: WovenCostingController, department: Department, items: list[CreateRequestItemDTO]) -> None:
        result = attempt(lambda: feature.create_sales_requests(CreateRequestsRequest(department=department,
                                                                                      items=items)))  # fmt: skip
        if result is None:
            return
        for failed in result.failed:
            st.error(failed, icon="⛔")
        if result.created:
            set_flash(self.state, *with_mail(result))
            st.rerun()

    # ---- UC-56 / UC-57 / UC-58 ----------------------------------------------------------------------------------------
    def _list(self, feature: WovenCostingController, department: Department, data: ReviewListResponse,
              waiting: bool) -> None:  # fmt: skip
        items = [i for i in data.items if (i.status == ReviewStatus.WAITING) == waiting]
        name = "waiting" if waiting else "checked"
        if not items:
            st.caption("Không có phiếu nào." if waiting else "Chưa kiểm phiếu nào.")
            return
        self._review_table(feature, department, items, name, ReviewSource.LIST)

    def _review_table(self, feature: WovenCostingController, department: Department, items: list[ReviewItemDTO],
                      name: str, source: ReviewSource) -> None:  # fmt: skip
        """2026-12-02 (user choice a): every detail in the row; tick Duyệt / Từ chối + reason, one save for all."""
        rows = [{IDX: n, OPEN: False, **_wide_row(i), APPROVE: False, REJECT: False, REASON: ""}
                for n, i in enumerate(items)]  # fmt: skip
        info = [c for c in rows[0] if c not in (IDX, OPEN, APPROVE, REJECT, REASON)]
        config = {**ROW_CONFIG, "Số lượng (m)": MONEY, "Chi phí nhuộm (đ/m)": MONEY, "Chi phí dệt (đ/m)": MONEY,
                  OPEN: st.column_config.CheckboxColumn(OPEN, width="small", help="Tick để mở phiếu, duyệt ngay trên phiếu."),
                  APPROVE: st.column_config.CheckboxColumn(APPROVE), REJECT: st.column_config.CheckboxColumn(REJECT),
                  REASON: st.column_config.TextColumn(REASON, max_chars=500)}  # fmt: skip
        order = [OPEN, *info[:3], APPROVE, REJECT, REASON, *info[3:]]
        rev = self.state.get(OPEN_REV, 0)  # BR-162: a new table after opening, so the "Mở" tick does not stay
        edited = editable_table(rows, key=self.key(f"table.{name}.{len(items)}.{rev}"), columns=[IDX, *order],
                                column_config=config, column_order=order, disabled=info)  # fmt: skip
        opened = next((items[int(r[IDX])] for r in edited if r.get(OPEN)), None)
        if opened is not None:  # BR-162 (2026-12-08): open the document right here, with the department box
            self.state.set(OPEN_REV, rev + 1)
            self.state.set(FROM_REVIEW, (opened.doc_id, opened.line_no))
            if opened.doc_type == ReviewDocType.COSTSHEET:
                open_costsheet(self, opened.doc_id)
            else:
                open_job(self, opened.doc_id)
        approve, reject, errors = [], [], []
        for row in edited:
            n = int(row[IDX])
            item = items[n]
            target = ReviewTargetDTO(doc_type=item.doc_type, doc_id=item.doc_id, line_no=item.line_no,
                                     reason=str(row.get(REASON) or "").strip())  # fmt: skip
            if row.get(APPROVE) and row.get(REJECT):
                errors.append(f"Dòng {n + 1}: chỉ chọn Duyệt hoặc Từ chối.")
            elif row.get(REJECT):
                if len(target.reason) < 5:
                    errors.append(f"Dòng {n + 1}: vui lòng nhập lý do từ chối (ít nhất 5 ký tự).")
                reject.append(target)
            elif row.get(APPROVE):
                approve.append(target)
        st.caption(
            "Tick Duyệt hoặc Từ chối (kèm lý do) ở nhiều dòng rồi bấm Lưu kết quả kiểm; tick Mở để mở phiếu và duyệt "
            "ngay trên phiếu. Kéo ngang để xem đủ cột."
        )
        labels = {f"{n + 1}. {_label(i)}": i for n, i in enumerate(items)}
        with st.container(horizontal=True, gap="small", vertical_alignment="bottom"):
            save = st.button(f"Lưu kết quả kiểm ({len(approve)} duyệt, {len(reject)} từ chối)", type="primary",
                             icon=":material/done_all:", key=self.key(f"save.{name}"),
                             disabled=not approve and not reject)  # fmt: skip
            picked = st.selectbox("Phiếu", list(labels), index=None, placeholder="Chọn 1 phiếu để yêu cầu OC",
                                  key=self.key(f"pick.{name}"))  # fmt: skip
            one = labels.get(picked) if picked else None
            ask = st.button("Yêu cầu Sales nhập OC", icon=":material/tag:", key=self.key(f"ask.{name}"),
                            disabled=one is None or bool(one.oc_no) or one.doc_type != ReviewDocType.COSTSHEET)  # fmt: skip
        if save:
            if errors:
                for error in errors:
                    st.error(error, icon="⛔")
            else:
                returned = sum(
                    1
                    for t in reject
                    if next(i for i in items if i.doc_id == t.doc_id and i.line_no == t.line_no).doc_status.value
                    == "Chờ duyệt"
                )
                question = f"Duyệt {len(approve)} phiếu, từ chối {len(reject)} phiếu?"
                if returned:
                    question += f"\n\n{returned} phiếu đang chờ duyệt bị từ chối sẽ được trả lại cho Sales."
                confirm_dialog(
                    self.state, self.key(f"dialog.{name}"), "Lưu kết quả kiểm", question, "Lưu",
                    lambda _: with_mail(feature.bulk_review_items(BulkReviewItemsRequest(
                        department=department, approve=approve, reject=reject, source=source))),
                )  # fmt: skip
        if ask and one is not None:
            self._send(feature, department, [CreateRequestItemDTO(kind=RequestKind.ENTER_OC, doc_id=one.doc_id,
                                                                  sales_username=one.sales_username)])  # fmt: skip

    # ---- UC-61 / UC-62 / UC-63 the OC file --------------------------------------------------------------------------
    def _file(self, feature: WovenCostingController, department: Department) -> None:
        with panel("Tải danh sách OC", icon="⬆️",
                   description="Cột OC bắt buộc; Mã hàng, Nguyên liệu, Cấp màu, Quy trình, Ngày, Buyer không bắt buộc "
                               "(ô trống thì app không so phần đó)."):  # fmt: skip
            file = file_upload("File OC (.xlsx)", types=[".xlsx", ".xls"], key=self.key("oc_file"))
            preview = self.state.get(PREVIEW)
            if preview is not None and (file is None or preview[0] != file.filename):
                self.state.pop(PREVIEW)
                preview = None
            with st.container(horizontal=True, gap="small"):
                download_button(lambda: feature.download_oc_template(EmptyRequest()), label="Tải file mẫu",
                                key=self.key("oc_template"), file_name="mau-file-oc-nganh.xlsx")  # fmt: skip
                check = st.button("Kiểm tra", icon=":material/fact_check:", disabled=file is None,
                                  key=self.key("oc_check"))  # fmt: skip
                save = st.button("Lưu file OC", type="primary", icon=":material/save:", key=self.key("oc_save"),
                                 disabled=preview is None or preview[1].row_count == 0)  # fmt: skip
            if check and file is not None:
                result = attempt(lambda: feature.preview_oc_file(OcFileRequest(department=department, file=file)))
                if result is not None:
                    self.state.set(PREVIEW, (file.filename, result))
                    st.rerun()  # draw "Lưu file OC" enabled
            if save and file is not None:
                saved = attempt(lambda: feature.save_oc_file(OcFileRequest(department=department, file=file)))
                if saved is not None:
                    self.state.pop(PREVIEW)
                    self.state.set(UPLOAD, saved.upload_id)
                    set_flash(self.state, saved.message)
                    st.rerun()
            if preview is not None:
                p = preview[1]
                st.info(p.message, icon="ℹ️")
                data_table([_row(i) for i in p.matched], column_config=ROW_CONFIG,
                           empty_message="Không ghép được phiếu nào.")  # fmt: skip
                if p.unmatched:
                    data_table([{"Số OC": u.oc_no, "Mã hàng": u.item_code, "Buyer": u.buyer, "Lý do": u.reason,
                                 "Sales gợi ý": u.sales_name} for u in p.unmatched])  # fmt: skip
        uploads = feature.list_oc_uploads(OcUploadRequest(department=department)).uploads
        if not uploads:
            return
        names = {
            u.id: f"{u.file_name} · {local_dt(u.created_at):%d/%m/%Y %H:%M} · {u.uploaded_by_name}" for u in uploads
        }
        current = self.state.get(UPLOAD) if self.state.get(UPLOAD) in names else uploads[0].id
        chosen = st.selectbox("Lần tải", list(names), index=list(names).index(current), format_func=names.get,
                              key=self.key(f"upload.{current}"))  # fmt: skip
        if chosen != current:
            self.state.set(UPLOAD, chosen)
            st.rerun()
        shown = feature.get_oc_upload(OcUploadRequest(department=department, upload_id=current))
        self._matched(feature, department, shown)
        self._unmatched(feature, department, shown)

    def _matched(self, feature: WovenCostingController, department: Department, shown: OcFileResponse) -> None:
        with panel(f"Ghép được ({len(shown.matched)})", icon="✅",
                   description="Đánh dấu Từ chối và ghi lý do ở các dòng sai; các dòng còn lại đang Chờ kiểm sẽ được "
                               "duyệt khi bấm \"Duyệt tất cả các dòng còn lại\"."):  # fmt: skip
            rows = [{IDX: n, **_row(i), REJECT: False, REASON: ""} for n, i in enumerate(shown.matched)]
            columns = [IDX, *(_row(shown.matched[0]) if shown.matched else {}), REJECT, REASON]
            order = [c for c in columns if c != IDX]
            edited = editable_table(
                rows, key=self.key(f"matched.{shown.upload_id}"), columns=columns,
                column_config={**ROW_CONFIG, REJECT: st.column_config.CheckboxColumn(REJECT),
                               REASON: st.column_config.TextColumn(REASON, max_chars=500)},
                column_order=order, disabled=[c for c in order if c not in (REJECT, REASON)],
            ) if shown.matched else []  # fmt: skip
            if not shown.matched:
                st.caption("Không có phiếu nào ghép được.")
                return
            rejected = []
            for row in edited:
                if row.get(REJECT):
                    item = shown.matched[int(row[IDX])]
                    rejected.append(ReviewTargetDTO(doc_type=item.doc_type, doc_id=item.doc_id, line_no=item.line_no,
                                                    reason=str(row.get(REASON) or "").strip()))  # fmt: skip
            waiting = sum(1 for i in shown.matched if i.status == ReviewStatus.WAITING)
            keys = {(t.doc_id, t.line_no) for t in rejected}
            approve_count = sum(1 for i in shown.matched if i.status == ReviewStatus.WAITING
                                and (i.doc_id, i.line_no) not in keys)  # fmt: skip
            go = st.button("Duyệt tất cả các dòng còn lại", type="primary", icon=":material/done_all:",
                           key=self.key("bulk"), disabled=not waiting and not rejected)  # fmt: skip
        if go:
            confirm_dialog(
                self.state, self.key("bulk_dialog"), "Duyệt hàng loạt",
                f"Từ chối {len(rejected)} phiếu, duyệt {approve_count} phiếu còn lại?", "Đồng ý",
                lambda _: with_mail(feature.bulk_review_oc_file(BulkReviewRequest(
                    department=department, upload_id=shown.upload_id, rejected=rejected))),
            )  # fmt: skip

    def _unmatched(self, feature: WovenCostingController, department: Department, shown: OcFileResponse) -> None:
        if not shown.unmatched:
            return
        options = {_sales_label(s): s.username for s in shown.sales_users}
        with panel(f"Chưa ghép được ({len(shown.unmatched)})", icon="❓",
                   description="Chọn Sales nhận và đánh dấu Gửi để yêu cầu Sales tính giá / gửi duyệt."):  # fmt: skip
            rows = []
            for n, u in enumerate(shown.unmatched):
                label = next((k for k, v in options.items() if v == u.sales_username), None)
                rows.append({IDX: n, "Số OC": u.oc_no, "Mã hàng": u.item_code, "Buyer": u.buyer, "Lý do": u.reason,
                             "Yêu cầu đang chờ": u.open_request, SALES: label, SEND: False})  # fmt: skip
            columns = [IDX, "Số OC", "Mã hàng", "Buyer", "Lý do", "Yêu cầu đang chờ", SALES, SEND]
            edited = editable_table(
                rows, key=self.key(f"unmatched.{shown.upload_id}"), columns=columns,
                column_config={SALES: st.column_config.SelectboxColumn(SALES, options=list(options)),
                               SEND: st.column_config.CheckboxColumn(SEND)},
                column_order=columns[1:], disabled=columns[1:6],
            )  # fmt: skip
            note = st.text_input("Lời nhắn cho Sales", max_chars=500, key=self.key("request_note"))
            items = [
                CreateRequestItemDTO(kind=RequestKind.PRICE_OC, oc_no=shown.unmatched[int(r[IDX])].oc_no,
                                     item_code=shown.unmatched[int(r[IDX])].item_code,
                                     buyer=shown.unmatched[int(r[IDX])].buyer,
                                     sales_username=options.get(str(r.get(SALES) or ""), ""), note=note or "")
                for r in edited
                if r.get(SEND)
            ]  # fmt: skip
            send = st.button(f"Gửi yêu cầu Sales ({len(items)})", icon=":material/send:", key=self.key("send"),
                             disabled=not items)  # fmt: skip
        if send:
            self._send(feature, department, items)
