"""Screen 11 - Báo cáo doanh thu ngành (extension 2026-12-02, UC-65..UC-68): monthly volume file -> revenue per OC.
2026-12-21 (UC-105..UC-108, BR-195..BR-204): Thực tế / Kế hoạch versions, statuses + checks on the report, Sales requests
under the details, comparison of two versions, report rate of the year."""

from datetime import date
from decimal import Decimal
from typing import Any

from backend.core.base import EmptyRequest
from backend.core.gateway import gateway
from backend.features.woven_costing import WovenCostingController
from backend.features.woven_costing.dto.department_dto import (
    CreateRequestItemDTO,
    CreateRequestsRequest,
    Department,
    RequestKind,
)
from backend.features.woven_costing.dto.revenue_dto import (
    ReportDepartment,
    ReportStatus,
    ReportType,
    RevenueCompareRequest,
    RevenueCompareResponse,
    RevenueFileRequest,
    RevenueLineDTO,
    RevenueReportRequest,
    RevenueReportResponse,
    RevenueReviewRequest,
    RevenueReviewRowDTO,
)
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
from frontend.features.woven_costing.components.numbers import local_dt
from frontend.features.woven_costing.components.report_recipients import recipients_dialog
from frontend.features.woven_costing.components.woven_page import WovenPage

DEPARTMENT = "rev.department"
DRAFT_HINT = "Bản nháp. Bỏ tick người chưa cần nhận."  # BR-227, BR-229
SENT = "rev.sent"  # message of the last "Gửi yêu cầu Sales", shown under that button
SENT_ROUND = "rev.sent_round"  # grows after each successful send: the ticks of the table are cleared
CHECKED = "rev.checked"  # message of the last "Lưu kết quả kiểm"
CHECK_ROUND = "rev.check_round"
PREVIEW = "rev.preview"  # (file name, month, year, RevenueReportResponse) of the file being checked
COSTS = (("Nhân công", "labor"), ("Khấu hao", "depreciation"), ("Điện", "power"), ("Vật tư", "material"),
         ("CPQL", "overhead"), ("Hóa chất", "chemical"), ("Nhiên liệu", "fuel"), ("GC ngoài", "outsourcing"))  # fmt: skip
REVIEW_DEPARTMENT = {
    ReportDepartment.HCM: Department.HCM,
    ReportDepartment.TCDN: Department.TCDN,
    ReportDepartment.WEAVING_HCM: Department.WEAVING_HCM,  # BR-125 (2026-12-02)
}
MONEY = st.column_config.NumberColumn(format="localized")
PERCENT = st.column_config.NumberColumn(format="%.1f%%")
ACTUAL, PLAN = ReportType.ACTUAL.value, ReportType.PLAN.value
GAP_MARK = "🟠 "  # BR-198: rows with a gap stand out in the table
SE_MARK = "🟦 "  # 2026-12-22 (d) UI 2a: the NGC se rows (kg) stand out at the end of the weaving table


def _sales_labels(people: list[tuple[str, str]]) -> dict[str, str]:
    """BR-172: username -> name shown in "Sales nhận" (name + username when two people share a name)."""
    names: dict[str, str] = {}
    for username, name in people:
        if username:
            names.setdefault(username, name or username)
    count: dict[str, int] = {}
    for name in names.values():
        count[name] = count.get(name, 0) + 1
    return {u: (n if count[n] == 1 else f"{n} ({u})") for u, n in names.items()}


def _previous_month(today: date) -> tuple[int, int]:
    return (12, today.year - 1) if today.month == 1 else (today.month - 1, today.year)


def _clock(value: Any) -> str:
    """Local date and time "dd/mm/yyyy hh:mm" of a saved version."""
    shown = local_dt(value)
    return shown.strftime("%d/%m/%Y %H:%M") if shown else ""


def _usd(value: Decimal, rate: Decimal | None) -> str:
    return f"{format_number(value / rate)} USD" if rate else "USD: chưa có tỷ giá báo cáo"


def _row(line: RevenueLineDTO, weaving: bool = False) -> dict[str, Any]:
    """One row of the details; the weaving report (2026-12-22 (d), BR-214 / BR-216) shows ĐVT and Giá nhận GC instead
    of the dyeing columns Nhuộm?, Nguyên liệu, Cấp màu, GC?."""
    per = "đ/ĐVT" if weaving else "đ/m"
    row: dict[str, Any] = {"STT": line.no,
                           "Loại hàng": (SE_MARK if line.unit_name == "kg" else "") + line.kind,
                           "Số OC": line.oc_no, "Mặt hàng": line.item_code, "Quy trình": line.process}  # fmt: skip
    if weaving:
        row |= {"Khách hàng": line.customer, "Sản lượng": float(line.meters), "ĐVT": line.unit_name}
    else:
        row |= {"Nhuộm?": line.dyed, "Nguyên liệu": line.material, "Cấp màu": line.color_level,
                "Khách hàng": line.customer, "Sản lượng (m)": line.meters}  # fmt: skip
    row |= {"Số kg": format_number(line.kg, 2) if line.kg else "", "Nguồn đơn giá": line.source,
            "Trạng thái phiếu": line.doc_status, "Ngành kiểm": line.review_status,
            "Chỗ lệch": (GAP_MARK + "; ".join(line.gaps)) if line.gaps else ""}  # fmt: skip
    for label, field in COSTS:
        row[f"{label} ({per})"] = round(float(getattr(line.unit, field)), 2)  # mixed file / costsheet decimals
    row[f"Tổng {per}"] = round(float(line.unit.total), 2)
    for label, field in COSTS:
        row[f"{label} (đ)"] = round(getattr(line.amount, field))
    row["Tổng doanh thu (đ)"] = round(line.amount.total)
    row["Chênh lệch GC (đ)"] = format_number(line.gp) if line.is_job else ""
    if weaving:
        row["Giá nhận GC"] = format_number(line.job_price) if line.is_job and line.job_price else ""
    else:
        row["GC?"] = line.outsource_scope
    row["Ghi chú"] = ("⚠️ " + line.note) if not line.priced or line.note.startswith("Chưa có giá") else line.note
    return row


class RevenueReportPage(WovenPage):
    title = "Báo cáo doanh thu · Factory Revenue report"
    icon = "📊"
    slug = "bao-cao-doanh-thu"
    menu_group = "Ngành · Factory"
    description = "Báo cáo doanh thu ngành theo tháng: sản lượng ngành tải lên × đơn giá trên phiếu Sales đã duyệt."

    def render(self) -> None:
        show_flash(self.state)
        feature = gateway.open(WovenCostingController)
        default_month, default_year = _previous_month(date.today())
        c1, c0, c2, c3 = st.columns([2, 1.2, 1, 1])
        kind_label = c0.segmented_control("Loại", [ACTUAL, PLAN], default=ACTUAL, required=True,
                                          key=self.key("type"))  # fmt: skip
        report_type = ReportType(kind_label or ACTUAL)
        month = c2.selectbox("Tháng", list(range(1, 13)), index=default_month - 1, key=self.key("month"))
        year = c3.number_input("Năm", min_value=2020, max_value=2100, value=default_year, step=1, key=self.key("year"))
        plan_no = self.state.get(self.key(f"plan.{month}.{year}")) if report_type == ReportType.PLAN else None
        request = RevenueReportRequest(department=self.state.get(DEPARTMENT), month=int(month), year=int(year),
                                       report_type=report_type, plan_no=plan_no)  # fmt: skip
        data = attempt(lambda: feature.get_revenue_report(request))
        if data is None:
            return
        if data.department is None:
            empty_state("Tài khoản của bạn chưa có vai trò ngành.", "Liên hệ quản trị viên để được cấp vai trò ngành.")
            return
        department = data.department
        request = request.model_copy(update={"department": department})
        with c1:
            if len(data.departments) > 1:
                picked = st.segmented_control("Ngành", [d.value for d in data.departments], default=department.value,
                                              required=True, key=self.key("department"))  # fmt: skip
                if picked and picked != department.value:
                    self.state.set(DEPARTMENT, ReportDepartment(picked))
                    self.state.pop(PREVIEW)
                    st.rerun()
            else:
                st.markdown(f"**Ngành:** {department.value}")
        if report_type == ReportType.PLAN:
            request = self._plan_picker(request, data)
        self._caption(data, report_type)
        locked = data.status == ReportStatus.LOCKED and report_type == ReportType.ACTUAL
        if data.newly_priced and not locked:  # BR-173 (2026-12-09)
            st.warning(f"Đã có giá cho {data.newly_priced} OC trước đây chưa có đơn giá. Bấm \"Tính lại báo cáo\" "
                       "để cập nhật.", icon=":material/update:")  # fmt: skip
        shown = self._upload(feature, request, data, locked)
        self._report(feature, request, shown, saved=shown is data and data.exists)
        self._actions(feature, request, data, locked)
        self._months(data)

    # ---- BR-203 ----------------------------------------------------------------------------------------------------------
    def _plan_picker(self, request: RevenueReportRequest, data: RevenueReportResponse) -> RevenueReportRequest:
        plans = [v for v in data.versions if v.report_type == ReportType.PLAN]
        if not plans:
            st.caption(f"Tháng {request.month:02d}/{request.year} chưa có bản kế hoạch nào.")
            return request
        labels = {f"{v.label} – {v.saved_by_name} – {_clock(v.saved_at)}": v.plan_no for v in reversed(plans)}
        current = next((name for name, no in labels.items() if no == data.plan_no), next(iter(labels)))
        picked = st.selectbox("Bản kế hoạch", list(labels), index=list(labels).index(current), key=self.key("plan"))
        chosen = labels[picked]
        if chosen != data.plan_no:
            self.state.set(self.key(f"plan.{request.month}.{request.year}"), chosen)
            st.rerun()
        return request.model_copy(update={"plan_no": chosen})

    def _caption(self, data: RevenueReportResponse, report_type: ReportType) -> None:
        if report_type == ReportType.PLAN:
            if data.exists:
                st.caption(f"**{data.label}** tháng {data.month:02d}/{data.year} · lưu bởi {data.saved_by_name} lúc "
                           f"{_clock(data.saved_at)} · file {data.file_name}")  # fmt: skip
        else:
            status = data.status.value if data.exists and data.status else "Chưa có báo cáo"
            st.caption(f"Trạng thái tháng {data.month:02d}/{data.year}: **{status}**"
                       + (f" · chốt bởi {data.locked_by_name}" if data.locked_by_name else "")
                       + (f" · file {data.file_name} ({data.uploaded_by_name})" if data.file_name else ""))  # fmt: skip
        if data.rate_message:
            st.warning(data.rate_message, icon="⚠️")  # BR-200

    # ---- UC-65 / UC-107 -----------------------------------------------------------------------------------------------
    def _upload(self, feature: WovenCostingController, request: RevenueReportRequest, data: RevenueReportResponse,
                locked: bool) -> RevenueReportResponse:  # fmt: skip
        """The saved report, or the preview of the file being checked."""
        if locked:
            self.state.pop(PREVIEW)
            return data
        plan = request.report_type == ReportType.PLAN
        title = "Tải file kế hoạch" if plan else "Tải file sản lượng"
        with panel(title, icon="⬆️", description="Cột OC và Sản lượng bắt buộc (kế hoạch: sản lượng dự kiến); 8 cột "
                                                  "đơn giá chỉ điền cho hàng HT."):  # fmt: skip
            file = file_upload("File sản lượng (.xlsx)", types=[".xlsx", ".xls"], key=self.key(f"file.{plan}"))
            preview = self.state.get(PREVIEW)
            key = (file.filename if file else None, request.month, request.year, request.department, plan)
            if preview is not None and preview[0] != key:
                self.state.pop(PREVIEW)
                preview = None
            with st.container(horizontal=True, gap="small"):
                download_button(lambda: feature.download_volume_template(EmptyRequest()), label="Tải file mẫu",
                                key=self.key("template"), file_name="mau-file-san-luong.xlsx")  # fmt: skip
                check = st.button(
                    "Kiểm tra", icon=":material/fact_check:", disabled=file is None, key=self.key("check")
                )
                save = st.button("Lưu kế hoạch" if plan else "Lưu báo cáo", type="primary", icon=":material/save:",
                                 key=self.key("save"), disabled=preview is None)  # fmt: skip
                recalc = not plan and data.exists and st.button(
                    "Tính lại báo cáo",
                    icon=":material/refresh:",
                    key=self.key("recalc"),
                    help="Ghép lại đơn giá cho các OC của file đã lưu, không cần tải file lại.",
                )  # UC-101 (2026-12-09)
            if recalc:
                def recalculate(keys: list[str]) -> tuple[str, list[str]]:
                    done = feature.recalculate_revenue_report(request.model_copy(update={"recipients": keys}))
                    self.state.pop(PREVIEW)
                    return with_mail(done)

                recipients_dialog(
                    self, feature, request, key=self.key("recalc_to"), title="Tính lại báo cáo",
                    question=f"Tính lại báo cáo tháng {request.month:02d}/{request.year}. Email sẽ gửi cho:",
                    hint=DRAFT_HINT, send_label="Tính lại và gửi email", skip_label="Tính lại, không gửi email",
                    action=recalculate,
                )  # fmt: skip
            if check and file is not None:
                file_request = RevenueFileRequest(file=file, **request.model_dump())
                result = attempt(lambda: feature.preview_revenue_report(file_request))
                if result is not None:
                    self.state.set(PREVIEW, (key, result))
                    st.rerun()
            if save and file is not None:
                self._store_file(feature, request, data, file)
            if preview is not None:
                st.info(f"Xem trước (chưa lưu): {preview[1].message}", icon="ℹ️")
                return preview[1]
        return data

    def _store_file(self, feature: WovenCostingController, request: RevenueReportRequest, data: RevenueReportResponse,
              file: Any) -> None:  # fmt: skip
        file_request = RevenueFileRequest(file=file, **request.model_dump())
        if request.report_type == ReportType.PLAN:  # UC-107: always a new version
            saved = attempt(lambda: feature.save_revenue_plan(file_request))
            if saved is not None:
                self.state.pop(PREVIEW)
                self.state.set(self.key(f"plan.{request.month}.{request.year}"), saved.plan_no)
                set_flash(self.state, saved.message)
                st.rerun()
            return

        def run(keys: list[str]) -> tuple[str, list[str]]:  # UC-113: the people still ticked, [] = no e-mail
            saved = feature.save_revenue_report(file_request.model_copy(update={"recipients": keys}))
            self.state.pop(PREVIEW)
            return with_mail(saved)

        month = f"{request.month:02d}/{request.year}"
        question = (f"Tháng {month} đã có báo cáo Nháp, sẽ thay bằng file {file.filename}. Email sẽ gửi cho:"
                    if data.exists else f"Lưu báo cáo tháng {month}. Email sẽ gửi cho:")  # fmt: skip
        recipients_dialog(self, feature, request, key=self.key("save_to"), title="Lưu báo cáo", question=question,
                          hint=DRAFT_HINT, send_label="Lưu và gửi email", skip_label="Lưu, không gửi email",
                          action=run)  # fmt: skip

    # ---- UC-66 --------------------------------------------------------------------------------------------------------
    def _report(self, feature: WovenCostingController, request: RevenueReportRequest, data: RevenueReportResponse,
                saved: bool) -> None:  # fmt: skip
        department = request.department or ReportDepartment.TCDN
        compare_only = not data.lines
        if compare_only:
            empty_state("Chưa có báo cáo cho bản này.", "Tải file sản lượng, bấm Kiểm tra rồi Lưu.")
        else:
            self._totals(data)
        missing = [x for x in data.lines if not x.priced]
        if compare_only:
            if len(data.versions) > 1:
                self._compare(feature, request, data)
            return
        report, gaps, compare = st.tabs(["Báo cáo", f"OC chưa có đơn giá ({len(missing)})", "So sánh"],
                                        key=self.key("tabs"), on_change="rerun")  # fmt: skip
        with report:
            self._details(feature, request, data, saved)
            self._missing(feature, department, [x for x in missing if not x.ht_blocked], data)
        with gaps:
            self._missing_list(missing)
        with compare:
            self._compare(feature, request, data)

    def _totals(self, data: RevenueReportResponse) -> None:
        t, rate = data.totals, data.report_rate
        weaving = data.department == ReportDepartment.WEAVING_HCM
        volume = ([("Sản lượng dệt", f"{format_number(t.meters)} m"),
                   ("Sản lượng GC công đoạn", f"{format_number(t.kg_volume)} kg")] if weaving
                  else [("Sản lượng", f"{format_number(t.meters)} m")])  # fmt: skip  # BR-214, UI 1a
        stat_row([
            *volume,
            ("DT hàng công ty", format_number(t.company_revenue), _usd(t.company_revenue, rate)),
            ("DT nhận gia công", format_number(t.job_revenue), _usd(t.job_revenue, rate)),
            ("Chênh lệch GC", format_number(t.job_gp), _usd(t.job_gp, rate)),
            ("Tổng doanh thu", format_number(t.grand_total), _usd(t.grand_total, rate)),
        ])  # fmt: skip
        if rate:
            st.caption(f"Tỷ giá báo cáo: {format_number(rate)} · rê chuột lên ô số để xem USD.")
        items = {label: getattr(t.items, field) for label, field in COSTS[:-1]}
        if weaving:  # BR-216: no GC? on the weaving report
            items |= {"GC ngoài": t.items.outsourcing, "Tổng": t.items.total}
        else:
            items |= {"GC ngoài – toàn quy trình": t.outsourcing_full, "GC ngoài – công đoạn": t.outsourcing_stage,
                      "Tổng": t.items.total}  # fmt: skip
        data_table([{k: round(v or 0) for k, v in items.items()}], column_config=dict.fromkeys(items, MONEY))

    def _details(self, feature: WovenCostingController, request: RevenueReportRequest, data: RevenueReportResponse,
                 saved: bool) -> None:  # fmt: skip
        kinds = sorted({x.kind for x in data.lines})
        checks = sorted({x.review_status for x in data.lines if x.review_status})
        f1, f2, f3, f4, f5 = st.columns([1, 1.2, 1, 1, 0.8])
        kind = f1.selectbox("Loại hàng", ["Tất cả", *kinds], key=self.key("kind"))
        customer = f2.text_input("Khách hàng", key=self.key("customer"))
        source = f3.selectbox("Nguồn đơn giá", ["Tất cả", "Phiếu", "File ngành", "Chưa có đơn giá"],
                              key=self.key("source"))  # fmt: skip
        check = f4.selectbox("Ngành kiểm", ["Tất cả", *checks], key=self.key("check_filter"))
        only_gaps = f5.toggle("Chỉ dòng lệch", key=self.key("only_gaps"))
        rows = [
            x for x in data.lines
            if (kind == "Tất cả" or x.kind == kind)
            and (not customer or customer.lower() in x.customer.lower())
            and (source == "Tất cả" or x.source.startswith(source))
            and (check == "Tất cả" or x.review_status == check)
            and (not only_gaps or x.gaps)
        ]  # fmt: skip
        weaving = data.department == ReportDepartment.WEAVING_HCM
        money = {c: MONEY for c in _row(data.lines[0], weaving)
                 if ("(đ" in c and c != "Chênh lệch GC (đ)") or c in ("Tổng đ/m", "Tổng đ/ĐVT", "Sản lượng (m)", "Sản lượng")}
        if weaving:
            st.caption("Dòng 🟦 là hàng gia công se (NGC se): sản lượng tính bằng kg, đơn giá đ/kg. Quy trình ghi "
                       "\"(theo phiếu)\" là app tự ghi theo phiếu vì file để trống.")  # fmt: skip
        if not saved:
            data_table([_row(x, weaving) for x in rows], column_config=money)
            return
        self._review_table(feature, request, data, rows, money)

    def _review_table(self, feature: WovenCostingController, request: RevenueReportRequest,
                      data: RevenueReportResponse, rows: list[RevenueLineDTO], money: dict[str, Any]) -> None:  # fmt: skip
        """UC-105 (BR-197): tick "Duyệt" or "Từ chối" (+ reason) on the rows the department checks."""
        weaving = data.department == ReportDepartment.WEAVING_HCM
        table = [{"_i": n, "Duyệt": False, "Từ chối": False, "Lý do": "", **_row(x, weaving)} for n, x in enumerate(rows)]
        version = f"{data.month}.{data.year}.{data.label}.{len(rows)}.{self.state.get(CHECK_ROUND, 0)}"
        st.caption('Ngành tick "Duyệt" hoặc "Từ chối" (kèm lý do) ở dòng có phiếu đang Chờ kiểm / Từ chối rồi bấm '
                   '"Lưu kết quả kiểm". Dòng có 🟠 là dòng có chỗ lệch.')  # fmt: skip
        locked = [c for c in table[0] if c not in ("Duyệt", "Từ chối", "Lý do")] if table else []
        edited = editable_table(
            table, key=self.key(f"details.{version}"),
            column_order=[c for c in (table[0] if table else {}) if c != "_i"],
            column_config=money | {
                "Duyệt": st.column_config.CheckboxColumn("Duyệt", width="small"),
                "Từ chối": st.column_config.CheckboxColumn("Từ chối", width="small"),
                "Lý do": st.column_config.TextColumn("Lý do", max_chars=500, width="medium"),
            },
            disabled=locked,
        )  # fmt: skip
        ticked = [(rows[int(r["_i"])], r) for r in edited if r.get("Duyệt") or r.get("Từ chối")]
        allowed = [(x, r) for x, r in ticked if x.can_review]
        for x, _ in ticked:
            if not x.can_review:
                st.warning(f"Dòng {x.oc_no}: không kiểm ở đây ("
                           + (x.review_status or "không có phiếu") + ").", icon="⚠️")  # fmt: skip
        save = st.button(f"Lưu kết quả kiểm ({len(allowed)})", icon=":material/task_alt:", key=self.key("review"),
                         disabled=not allowed)  # fmt: skip
        show_flash(self.state, CHECKED)
        if not save:
            return
        review = RevenueReviewRequest(**request.model_dump(), rows=[
            RevenueReviewRowDTO(oc_no=x.oc_no, doc_id=x.doc_id, line_no=x.line_no, approve=bool(r.get("Duyệt")),
                                reject=bool(r.get("Từ chối")), reason=str(r.get("Lý do") or ""))
            for x, r in allowed
        ])  # fmt: skip

        def run(_: str | None) -> tuple[str, list[str]]:
            done = feature.review_revenue_lines(review)
            self.state.set(CHECK_ROUND, self.state.get(CHECK_ROUND, 0) + 1)
            return with_mail(done)

        confirm_dialog(self.state, self.key("review_dialog"), "Lưu kết quả kiểm",
                       f"Lưu kết quả kiểm {len(allowed)} phiếu?", "Lưu kết quả kiểm", run)  # fmt: skip

    def _missing_list(self, missing: list[RevenueLineDTO]) -> None:
        """The old tab, only to look at (2026-12-21: the requests are sent from the table under the details)."""
        if not missing:
            st.success("Mọi OC đều có đơn giá.", icon="✅")
            return
        data_table([{"Số OC": x.oc_no, "Loại hàng": x.kind, "Mặt hàng": x.item_code, "Khách hàng": x.customer,
                     "Sản lượng (m)": x.meters, "Lý do": x.suggest_reason or x.note,
                     "Trạng thái yêu cầu": f"Đã gửi {x.open_request_no}" if x.open_request_no else ""}
                    for x in missing], column_config={"Sản lượng (m)": MONEY})  # fmt: skip

    def _missing(self, feature: WovenCostingController, department: ReportDepartment,
                 missing: list[RevenueLineDTO], data: RevenueReportResponse) -> None:  # fmt: skip
        """BR-202 (BR-172): one row per OC without price (not HT), kind + "Sales nhận" filled in advance."""
        st.markdown("##### OC chưa có đơn giá – gửi Sales")
        if not missing:
            st.success("Không có OC nào cần gửi Sales.", icon="✅")
            return
        labels = _sales_labels([(u.username, u.name) for u in data.sales_users]
                               + [(x.suggest_sales_username, x.suggest_sales_name) for x in missing])  # fmt: skip
        by_label = {label: username for username, label in labels.items()}
        docs = {d.label: d.doc_id for x in missing for d in x.suggest_docs}
        rows = [{"_i": n, "Chọn": False, "Số OC": x.oc_no, "Mặt hàng": x.item_code, "Khách hàng": x.customer,
                 "Sản lượng (m)": x.meters, "Lý do": x.suggest_reason or x.note, "Loại yêu cầu": x.suggest_kind.value,
                 "Phiếu": x.suggest_docs[0].label if x.suggest_docs else None,
                 "Sales nhận": labels.get(x.suggest_sales_username) if x.suggest_sales_username else None,
                 "Trạng thái yêu cầu": f"Đã gửi {x.open_request_no}" if x.open_request_no else ""}
                for n, x in enumerate(missing)]  # fmt: skip
        st.caption('Tick các dòng cần gửi, kiểm tra "Loại yêu cầu", "Phiếu" (khi nhập OC cho phiếu) và "Sales nhận" '
                   'rồi bấm "Gửi yêu cầu Sales". Cột có dấu * là bắt buộc.')  # fmt: skip
        # the round grows after every successful send, so the table comes back without ticks (fix 2026-12-09)
        version = f"{data.month}.{data.year}.{department.value}.{len(missing)}.{self.state.get(SENT_ROUND, 0)}"
        edited = editable_table(
            rows, key=self.key(f"missing.{version}"),
            column_order=["Chọn", "Số OC", "Mặt hàng", "Khách hàng", "Sản lượng (m)", "Lý do", "Loại yêu cầu",
                          "Phiếu", "Sales nhận", "Trạng thái yêu cầu"],
            column_config={
                "Chọn": st.column_config.CheckboxColumn("Chọn", width="small"),
                "Loại yêu cầu": st.column_config.SelectboxColumn(
                    "Loại yêu cầu *", options=[k.value for k in RequestKind], required=True, width="medium"),
                "Phiếu": st.column_config.SelectboxColumn("Phiếu", options=sorted(docs), width="medium"),
                "Sales nhận": st.column_config.SelectboxColumn("Sales nhận *", options=sorted(by_label),
                                                               width="medium"),
                "Sản lượng (m)": MONEY,
            },
            disabled=["Số OC", "Mặt hàng", "Khách hàng", "Sản lượng (m)", "Lý do", "Trạng thái yêu cầu"],
        )  # fmt: skip
        picked = [r for r in edited if r.get("Chọn")]
        send = st.button(f"Gửi yêu cầu Sales ({len(picked)})", icon=":material/send:", key=self.key("send"),
                         disabled=not picked)  # fmt: skip
        show_flash(self.state, SENT)  # the result of the last send, right under the button (fix 2026-12-09)
        if not send:
            return
        note = f"Báo cáo doanh thu tháng {data.month:02d}/{data.year}: OC chưa có đơn giá"
        items = []
        for r in picked:
            x = missing[int(r["_i"])]
            kind = RequestKind(r.get("Loại yêu cầu") or RequestKind.PRICE_OC.value)
            items.append(CreateRequestItemDTO(
                kind=kind, oc_no=x.oc_no, item_code=x.item_code, buyer=x.customer,
                doc_id=docs.get(r.get("Phiếu") or "", "") if kind == RequestKind.ENTER_OC else "",
                sales_username=by_label.get(r.get("Sales nhận") or "", ""), note=note,
            ))  # fmt: skip
        review = REVIEW_DEPARTMENT[department]

        def run(_: str | None) -> tuple[str, list[str]]:
            result = feature.create_sales_requests(CreateRequestsRequest(department=review, items=items,
                                                                         from_report=True))  # fmt: skip
            if result.created:
                self.state.set(SENT_ROUND, self.state.get(SENT_ROUND, 0) + 1)
            message, warnings = with_mail(result)
            return message, [*result.failed, *warnings]

        confirm_dialog(self.state, self.key("send_dialog"), "Gửi yêu cầu Sales",
                       f"Gửi {len(items)} yêu cầu cho Sales?", "Gửi yêu cầu", run)  # fmt: skip

    # ---- UC-108 ---------------------------------------------------------------------------------------------------------
    def _compare(self, feature: WovenCostingController, request: RevenueReportRequest,
                 data: RevenueReportResponse) -> None:  # fmt: skip
        labels = [v.label for v in data.versions]
        if len(labels) < 2:
            st.info(f"Tháng {request.month:02d}/{request.year} chỉ có 1 bản báo cáo, chưa có gì để so sánh.", icon="ℹ️")
            return
        plans = [v.label for v in data.versions if v.report_type == ReportType.PLAN]
        default_a = plans[0] if plans else labels[0]
        default_b = ACTUAL if ACTUAL in labels and default_a != ACTUAL else labels[-1]
        c1, c2 = st.columns(2)
        a = c1.selectbox("Bản A", labels, index=labels.index(default_a), key=self.key(f"cmp_a.{request.month}"))
        b = c2.selectbox("Bản B", labels, index=labels.index(default_b), key=self.key(f"cmp_b.{request.month}"))
        base = request.model_dump(exclude={"report_type", "plan_no"})
        compare = RevenueCompareRequest(**base, a=a, b=b)
        result = attempt(lambda: feature.compare_revenue_reports(compare))
        if result is None:
            return
        self._compare_tables(result)
        download_button(lambda: feature.export_revenue_compare(compare), label="Xuất Excel so sánh",
                        key=self.key("cmp_export"),
                        file_name=f"SoSanh-BCDT-T{request.month:02d}-{request.year}.xlsx")  # fmt: skip

    def _compare_tables(self, result: RevenueCompareResponse) -> None:
        a, b = result.a, result.b
        data_table([{"Khoản mục": t.label, f"Bản A ({a})": t.a, f"Bản B ({b})": t.b, "Chênh lệch (B − A)": t.diff,
                     "%": t.pct} for t in result.totals],
                   column_config={f"Bản A ({a})": MONEY, f"Bản B ({b})": MONEY, "Chênh lệch (B − A)": MONEY,
                                  "%": PERCENT})  # fmt: skip
        f1, f2, f3, f4 = st.columns(4)
        only_a = f1.toggle("Chỉ có ở A", key=self.key("cmp_only_a"))
        only_b = f2.toggle("Chỉ có ở B", key=self.key("cmp_only_b"))
        price = f3.toggle("Đổi đơn giá", key=self.key("cmp_price"))
        limit = f4.number_input("Lệch sản lượng trên (%)", min_value=0.0, value=10.0, step=1.0,
                                key=self.key("cmp_limit"))  # fmt: skip
        use_limit = f4.toggle("Lọc lệch sản lượng", key=self.key("cmp_use_limit"))
        rows = [
            r for r in result.rows
            if (not only_a or "Chỉ có ở bản A" in r.note) and (not only_b or "Chỉ có ở bản B" in r.note)
            and (not price or "Đổi đơn giá" in r.note)
            and (not use_limit or (r.meters_pct is not None and abs(r.meters_pct) > Decimal(str(limit))))
        ]  # fmt: skip
        data_table([{"Số OC": r.oc_no, "Mặt hàng": r.item_code, "Sản lượng A": r.meters_a, "Sản lượng B": r.meters_b,
                     "Lệch sản lượng %": r.meters_pct, "Tổng đ/m A": r.unit_a, "Tổng đ/m B": r.unit_b,
                     "Doanh thu A": r.revenue_a, "Doanh thu B": r.revenue_b, "Chênh lệch": r.diff, "%": r.pct,
                     "Ghi chú": r.note} for r in rows],
                   column_config={c: MONEY for c in ("Sản lượng A", "Sản lượng B", "Tổng đ/m A", "Tổng đ/m B",
                                                     "Doanh thu A", "Doanh thu B", "Chênh lệch")}
                   | {"Lệch sản lượng %": PERCENT, "%": PERCENT},
                   empty_message="Không có OC nào theo bộ lọc.")  # fmt: skip

    # ---- UC-67 / UC-68 ----------------------------------------------------------------------------------------------
    def _actions(self, feature: WovenCostingController, request: RevenueReportRequest, data: RevenueReportResponse,
                 locked: bool) -> None:  # fmt: skip
        if not data.exists:
            return
        plan = request.report_type == ReportType.PLAN
        suffix = f"-KH{data.plan_no}" if plan else ""
        with st.container(horizontal=True, gap="small"):
            download_button(lambda: feature.export_revenue_report(request), label="Xuất Excel", key=self.key("export"),
                            file_name=f"BCDT-T{request.month:02d}-{request.year}{suffix}.xlsx")  # fmt: skip
            lock = not plan and st.button("Chốt tháng", icon=":material/lock:", key=self.key("lock"), disabled=locked)
        if lock:
            recipients_dialog(
                self, feature, request, key=self.key("lock_to"), title="Chốt tháng",
                question=f"Chốt báo cáo doanh thu {request.department.value if request.department else ''} tháng "
                f"{request.month:02d}/{request.year}? Sau khi chốt, số liệu giữ nguyên và không tải lại file được.",
                hint="Bản chính thức. Bỏ tick người không cần nhận email.", send_label="Chốt và gửi email",
                skip_label="Chốt, không gửi email",
                action=lambda keys: with_mail(
                    feature.lock_revenue_report(request.model_copy(update={"recipients": keys}))
                ),
            )  # fmt: skip

    def _months(self, data: RevenueReportResponse) -> None:
        if not data.months:
            return
        with panel("Các tháng đã lưu (Thực tế)", icon="🗓️"):
            data_table(
                [{"Tháng": f"{m.month:02d}/{m.year}", "Trạng thái": m.status.value, "Tổng doanh thu": round(m.total_revenue),
                  "Người chốt": m.locked_by_name or "", "Lúc chốt": _clock(m.locked_at) if m.locked_at else ""}
                 for m in data.months],
                column_config={"Tổng doanh thu": MONEY},
            )  # fmt: skip
