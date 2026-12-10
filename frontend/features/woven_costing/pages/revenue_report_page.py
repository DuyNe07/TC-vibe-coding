"""Screen 11 - Báo cáo doanh thu ngành (extension 2026-12-02, UC-65..UC-68): monthly volume file -> revenue per OC."""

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
    RevenueFileRequest,
    RevenueLineDTO,
    RevenueReportRequest,
    RevenueReportResponse,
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
from frontend.features.woven_costing.components.woven_page import WovenPage

DEPARTMENT = "rev.department"
SENT = "rev.sent"  # message of the last "Gửi yêu cầu Sales", shown under that button
SENT_ROUND = "rev.sent_round"  # grows after each successful send: the ticks of the table are cleared
PREVIEW = "rev.preview"  # (file name, month, year, RevenueReportResponse) of the file being checked
COSTS = (("Nhân công", "labor"), ("Khấu hao", "depreciation"), ("Điện", "power"), ("Vật tư", "material"),
         ("CPQL", "overhead"), ("Hóa chất", "chemical"), ("Nhiên liệu", "fuel"), ("GC ngoài", "outsourcing"))  # fmt: skip
REVIEW_DEPARTMENT = {
    ReportDepartment.HCM: Department.HCM,
    ReportDepartment.TCDN: Department.TCDN,
    ReportDepartment.WEAVING_HCM: Department.WEAVING_HCM,  # BR-125 (2026-12-02)
}
MONEY = st.column_config.NumberColumn(format="localized")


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


def _usd(value: Decimal, rate: Decimal | None) -> str:
    return f"{format_number(value / rate)} USD" if rate else "USD: chưa có tỷ giá"


def _row(line: RevenueLineDTO) -> dict[str, Any]:
    row: dict[str, Any] = {
        "STT": line.no, "Loại hàng": line.kind, "Số OC": line.oc_no, "Mặt hàng": line.item_code,
        "Quy trình": line.process, "Nguyên liệu": line.material, "Cấp màu": line.color_level,
        "Khách hàng": line.customer, "Sản lượng (m)": line.meters, "Số kg": format_number(line.kg, 2) if line.kg else "", "Nguồn đơn giá": line.source,
    }  # fmt: skip
    for label, field in COSTS:
        row[f"{label} (đ/m)"] = getattr(line.unit, field)
    row["Tổng đ/m"] = line.unit.total
    for label, field in COSTS:
        row[f"{label} (đ)"] = getattr(line.amount, field)
    row["Tổng doanh thu (đ)"] = line.amount.total
    row["Chênh lệch GC (đ)"] = line.gp if line.is_job else None
    row["Ghi chú"] = ("⚠️ " + line.note) if not line.priced else line.note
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
        c1, c2, c3 = st.columns([2, 1, 1])
        month = c2.selectbox("Tháng", list(range(1, 13)), index=default_month - 1, key=self.key("month"))
        year = c3.number_input("Năm", min_value=2020, max_value=2100, value=default_year, step=1, key=self.key("year"))
        request = RevenueReportRequest(department=self.state.get(DEPARTMENT), month=int(month), year=int(year))
        data = attempt(lambda: feature.get_revenue_report(request))
        if data is None:
            return
        if data.department is None:
            empty_state("Tài khoản của bạn chưa có vai trò ngành.", "Liên hệ quản trị viên để được cấp vai trò ngành.")
            return
        department = data.department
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
        status = data.status.value if data.exists and data.status else "Chưa có báo cáo"
        st.caption(f"Trạng thái tháng {data.month:02d}/{data.year}: **{status}**"
                   + (f" · chốt bởi {data.locked_by_name}" if data.locked_by_name else "")
                   + (f" · file {data.file_name} ({data.uploaded_by_name})" if data.file_name else ""))  # fmt: skip
        if data.message:
            st.warning(data.message, icon="⚠️")
        locked = data.status == ReportStatus.LOCKED
        if data.newly_priced and not locked:  # BR-173 (2026-12-09)
            st.warning(f"Đã có giá cho {data.newly_priced} OC trước đây chưa có đơn giá. Bấm \"Tính lại báo cáo\" "
                       "để cập nhật.", icon=":material/update:")  # fmt: skip
        shown = self._upload(feature, request.model_copy(update={"department": department}), data, locked)
        self._report(feature, department, shown, data.exchange_rate)
        self._actions(feature, request.model_copy(update={"department": department}), data, locked)
        self._months(data)

    # ---- UC-65 --------------------------------------------------------------------------------------------------------
    def _upload(self, feature: WovenCostingController, request: RevenueReportRequest, data: RevenueReportResponse,
                locked: bool) -> RevenueReportResponse:  # fmt: skip
        """The saved report, or the preview of the file being checked."""
        if locked:
            self.state.pop(PREVIEW)
            return data
        with panel("Tải file sản lượng", icon="⬆️",
                   description="Cột OC và Sản lượng bắt buộc; OC không có phiếu (ví dụ HT) điền thêm đơn giá đ/m."):  # fmt: skip
            file = file_upload("File sản lượng (.xlsx)", types=[".xlsx", ".xls"], key=self.key("file"))
            preview = self.state.get(PREVIEW)
            key = (file.filename if file else None, request.month, request.year, request.department)
            if preview is not None and preview[0] != key:
                self.state.pop(PREVIEW)
                preview = None
            with st.container(horizontal=True, gap="small"):
                download_button(lambda: feature.download_volume_template(EmptyRequest()), label="Tải file mẫu",
                                key=self.key("template"), file_name="mau-file-san-luong.xlsx")  # fmt: skip
                check = st.button(
                    "Kiểm tra", icon=":material/fact_check:", disabled=file is None, key=self.key("check")
                )
                save = st.button("Lưu báo cáo", type="primary", icon=":material/save:", key=self.key("save"),
                                 disabled=preview is None)  # fmt: skip
                recalc = data.exists and st.button(
                    "Tính lại báo cáo",
                    icon=":material/refresh:",
                    key=self.key("recalc"),
                    help="Ghép lại đơn giá cho các OC của file đã lưu, không cần tải file lại.",
                )  # UC-101 (2026-12-09)
            if recalc:
                done = attempt(lambda: feature.recalculate_revenue_report(request))
                if done is not None:
                    self.state.pop(PREVIEW)
                    set_flash(self.state, *with_mail(done))
                    st.rerun()
            if check and file is not None:
                file_request = RevenueFileRequest(file=file, **request.model_dump())
                result = attempt(lambda: feature.preview_revenue_report(file_request))
                if result is not None:
                    self.state.set(PREVIEW, (key, result))
                    st.rerun()
            if save and file is not None:
                file_request = RevenueFileRequest(file=file, **request.model_dump())

                def run(_: str | None) -> tuple[str, tuple[()]]:
                    self.state.pop(PREVIEW)
                    return with_mail(feature.save_revenue_report(file_request))

                if data.exists:
                    confirm_dialog(self.state, self.key("replace"), "Lưu báo cáo",
                                   f"Tháng {request.month:02d}/{request.year} đã có báo cáo Nháp. Thay bằng file "
                                   f"{file.filename}?", "Thay báo cáo", run)  # fmt: skip
                else:
                    saved = attempt(lambda: feature.save_revenue_report(file_request))
                    if saved is not None:
                        self.state.pop(PREVIEW)
                        set_flash(self.state, *with_mail(saved))
                        st.rerun()
            if preview is not None:
                st.info(f"Xem trước (chưa lưu): {preview[1].message}", icon="ℹ️")
                return preview[1]
        return data

    # ---- UC-66 --------------------------------------------------------------------------------------------------------
    def _report(self, feature: WovenCostingController, department: ReportDepartment, data: RevenueReportResponse,
                rate: Decimal | None) -> None:  # fmt: skip
        if not data.lines:
            empty_state("Chưa có báo cáo cho tháng này.", "Tải file sản lượng, bấm Kiểm tra rồi Lưu báo cáo.")
            return
        t = data.totals
        stat_row([
            ("Sản lượng", f"{format_number(t.meters)} m"),
            ("DT hàng công ty", format_number(t.company_revenue), _usd(t.company_revenue, rate)),
            ("DT nhận gia công", format_number(t.job_revenue), _usd(t.job_revenue, rate)),
            ("Chênh lệch GC", format_number(t.job_gp), _usd(t.job_gp, rate)),
            ("Tổng doanh thu", format_number(t.total_revenue), _usd(t.total_revenue, rate)),
        ])  # fmt: skip
        if rate:
            st.caption(f"USD theo tỷ giá tháng: {format_number(rate)} · rê chuột lên ô số để xem USD.")
        data_table([{label: getattr(t.items, field) for label, field in COSTS} | {"Tổng": t.items.total}],
                   column_config={label: MONEY for label, _ in COSTS} | {"Tổng": MONEY})  # fmt: skip
        missing = [x for x in data.lines if not x.priced]
        details, gaps = st.tabs(["Chi tiết", f"OC chưa có đơn giá ({len(missing)})"], key=self.key("tabs"),
                                on_change="rerun")  # fmt: skip
        with details:
            kinds = sorted({x.kind for x in data.lines})
            f1, f2, f3 = st.columns(3)
            kind = f1.selectbox("Loại hàng", ["Tất cả", *kinds], key=self.key("kind"))
            customer = f2.text_input("Khách hàng", key=self.key("customer"))
            source = f3.selectbox("Nguồn đơn giá", ["Tất cả", "Phiếu", "File ngành", "Chưa có đơn giá"],
                                  key=self.key("source"))  # fmt: skip
            rows = [
                x for x in data.lines
                if (kind == "Tất cả" or x.kind == kind)
                and (not customer or customer.lower() in x.customer.lower())
                and (source == "Tất cả" or x.source.startswith(source))
            ]  # fmt: skip
            money = {c: MONEY for c in _row(data.lines[0]) if "(đ" in c or c in ("Tổng đ/m", "Sản lượng (m)")}
            data_table([_row(x) for x in rows], column_config=money)
        with gaps:
            self._missing(feature, department, missing, data)

    def _missing(self, feature: WovenCostingController, department: ReportDepartment,
                 missing: list[RevenueLineDTO], data: RevenueReportResponse) -> None:  # fmt: skip
        """BR-172 (2026-12-09): one "Sales nhận" per row (filled in advance), one request per ticked row."""
        if not missing:
            st.success("Mọi OC đều có đơn giá.", icon="✅")
            return
        labels = _sales_labels([(u.username, u.name) for u in data.sales_users]
                               + [(x.suggest_sales_username, x.suggest_sales_name) for x in missing])  # fmt: skip
        by_label = {label: username for username, label in labels.items()}
        rows = [{"_i": n, "Chọn": False, "Số OC": x.oc_no, "Mặt hàng": x.item_code, "Khách hàng": x.customer,
                 "Sản lượng (m)": x.meters, "Lý do": x.note,
                 "Sales nhận": labels.get(x.suggest_sales_username) if x.suggest_sales_username else None,
                 "Trạng thái": f"Đã gửi {x.open_request_no}" if x.open_request_no else ""}
                for n, x in enumerate(missing)]  # fmt: skip
        st.caption(
            'Tick các dòng cần gửi, kiểm tra cột "Sales nhận" rồi bấm "Gửi yêu cầu Sales". Cột có dấu * là bắt buộc.'
        )
        # the round grows after every successful send, so the table comes back without ticks (fix 2026-12-09)
        version = f"{data.month}.{data.year}.{department.value}.{len(missing)}.{self.state.get(SENT_ROUND, 0)}"
        edited = editable_table(
            rows, key=self.key(f"missing.{version}"),
            column_order=["Chọn", "Số OC", "Mặt hàng", "Khách hàng", "Sản lượng (m)", "Lý do", "Sales nhận",
                          "Trạng thái"],
            column_config={
                "Chọn": st.column_config.CheckboxColumn("Chọn", width="small"),
                "Sales nhận": st.column_config.SelectboxColumn("Sales nhận *", options=sorted(by_label),
                                                               width="medium"),
                "Sản lượng (m)": MONEY,
            },
            disabled=["Số OC", "Mặt hàng", "Khách hàng", "Sản lượng (m)", "Lý do", "Trạng thái"],
        )  # fmt: skip
        picked = [r for r in edited if r.get("Chọn")]
        send = st.button(f"Gửi yêu cầu Sales ({len(picked)})", icon=":material/send:", key=self.key("send"),
                         disabled=not picked)  # fmt: skip
        show_flash(self.state, SENT)  # the result of the last send, right under the button (fix 2026-12-09)
        if not send:
            return
        note = f"Báo cáo doanh thu tháng {data.month:02d}/{data.year}: OC chưa có đơn giá"
        items = [CreateRequestItemDTO(kind=RequestKind.PRICE_OC, oc_no=missing[int(r["_i"])].oc_no,
                                      item_code=missing[int(r["_i"])].item_code,
                                      buyer=missing[int(r["_i"])].customer,
                                      sales_username=by_label.get(r.get("Sales nhận") or "", ""), note=note)
                 for r in picked]  # fmt: skip
        review = REVIEW_DEPARTMENT[department]
        result = attempt(lambda: feature.create_sales_requests(CreateRequestsRequest(department=review, items=items,
                                                                                      from_report=True)))  # fmt: skip
        if result is None:
            return
        if not result.created:
            for failed in result.failed:
                st.error(failed, icon="⛔")
            return
        message, warnings = with_mail(result)
        set_flash(self.state, message, [*result.failed, *warnings], key=SENT)
        self.state.set(SENT_ROUND, self.state.get(SENT_ROUND, 0) + 1)
        st.rerun()

    # ---- UC-67 / UC-68 ----------------------------------------------------------------------------------------------
    def _actions(self, feature: WovenCostingController, request: RevenueReportRequest, data: RevenueReportResponse,
                 locked: bool) -> None:  # fmt: skip
        if not data.exists:
            return
        with st.container(horizontal=True, gap="small"):
            download_button(lambda: feature.export_revenue_report(request), label="Xuất Excel", key=self.key("export"),
                            file_name=f"BCDT-T{request.month:02d}-{request.year}.xlsx")  # fmt: skip
            lock = st.button("Chốt tháng", icon=":material/lock:", key=self.key("lock"), disabled=locked)
        if lock:
            confirm_dialog(
                self.state, self.key("lock_dialog"), "Chốt tháng",
                f"Chốt báo cáo doanh thu {request.department.value if request.department else ''} tháng "
                f"{request.month:02d}/{request.year}? Sau khi chốt, số liệu giữ nguyên và không tải lại file được.",
                "Chốt tháng", lambda _: (feature.lock_revenue_report(request).message, ()),
            )  # fmt: skip

    def _months(self, data: RevenueReportResponse) -> None:
        if not data.months:
            return
        with panel("Các tháng đã lưu", icon="🗓️"):
            data_table(
                [{"Tháng": f"{m.month:02d}/{m.year}", "Trạng thái": m.status.value, "Tổng doanh thu": m.total_revenue,
                  "Người chốt": m.locked_by_name, "Lúc chốt": local_dt(m.locked_at)} for m in data.months],
                column_config={"Tổng doanh thu": MONEY,
                               "Lúc chốt": st.column_config.DatetimeColumn("Lúc chốt", format="DD/MM/YYYY HH:mm")},
            )  # fmt: skip
