"""Screen 1 - Danh sách costsheet (landing page): lọc, xem, tạo mới, xuất Excel (UC-27, UC-28); 2026-12-02 tải
costsheet từ file Excel (UC-69, UC-70); 2026-12-10 tải 1-30 file một lần (UC-103, UC-104)."""

from datetime import date, timedelta
from typing import Any

import streamlit as raw_st

from backend.core.base import EmptyRequest, UploadedFileDTO
from backend.core.gateway import gateway
from backend.features.woven_costing import WovenCostingController
from backend.features.woven_costing.dto.common_dto import (
    CostsheetStatus,
    DyePlant,
    OrderType,
    PriceType,
    RoleCode,
    SaleForm,
)
from backend.features.woven_costing.dto.costsheet_import_dto import (
    CostsheetFileRequest,
    CostsheetImportResponse,
    HeaderChoiceDTO,
)
from backend.features.woven_costing.dto.list_dto import ListCostsheetsRequest
from frontend.features.woven_costing.components.adjust_box import adjust_table, header_choice, name_pairs_box
from frontend.features.woven_costing.components.costsheet_batch_import import (
    BATCH,
    BATCH_RESULT,
    UPLOAD_REV,
    batch_import,
)
from frontend.features.woven_costing.components.costsheet_order import customer_box
from frontend.features.woven_costing.components.errors import attempt
from frontend.features.woven_costing.components.excel_import import anomaly_table, compare_table
from frontend.features.woven_costing.components.flash import set_flash, show_flash
from frontend.features.woven_costing.components.i18n import (
    data_table,
    download_button,
    format_number,
    panel,
    st,
    stat_row,
)
from frontend.features.woven_costing.components.labels import enum_values, num, status_column, team_text, text, to_pct
from frontend.features.woven_costing.components.navigation import new_costsheet, open_costsheet
from frontend.features.woven_costing.components.numbers import local_dt
from frontend.features.woven_costing.components.roles import has_any
from frontend.features.woven_costing.components.woven_page import WovenPage

RECENT_DAYS = 90
IMPORT_PREVIEW = "cs_list.import_preview"
IMPORT_SHEETS = "cs_list.import_sheets"  # (file, costing sheets of the file) - fix 2026-12-03 (4a)
PRICE_FROM_FILE = "cs_list.price_from_file"  # BR-185 (2026-12-10): price type read from the file, put in the box
PRICE_READ_FOR = "cs_list.price_read_for"  # the file whose price type was already read (sales may change it after)
COLUMNS = {
    "Số costsheet": st.column_config.TextColumn("Số costsheet", pinned=True),
    "Phiên bản": st.column_config.NumberColumn("Phiên bản", format="v%d", width="small"),
    "Trạng thái": status_column(),
    "Ngày tính giá": st.column_config.DateColumn("Ngày tính giá", format="DD/MM/YYYY"),
    "Team": st.column_config.TextColumn("Team", width="small"),
    "Nhà máy nhuộm": st.column_config.TextColumn("Nhà máy nhuộm", width="small"),
    "Loại giá": st.column_config.TextColumn("Loại giá", width="small"),
    "Số mét": st.column_config.NumberColumn("Số mét", format="localized"),
    "Giá mộc mua ngoài (VND/m)": st.column_config.NumberColumn("Giá mộc mua ngoài (VND/m)", format="localized"),
    "Giá bán (VND/m)": st.column_config.NumberColumn("Giá bán (VND/m)", format="localized"),
    "Giá bán (USD/m)": st.column_config.NumberColumn("Giá bán (USD/m)", format="%.4f"),
    "Giá vốn (VND/m)": st.column_config.NumberColumn("Giá vốn (VND/m)", format="localized"),
    "F&I (VND/m)": st.column_config.NumberColumn("F&I (VND/m)", format="localized"),
    "GP%": st.column_config.NumberColumn("GP%", format="%.2f %%"),
    "OP%": st.column_config.NumberColumn("OP%", format="%.2f %%"),
    "Ngày duyệt": st.column_config.DatetimeColumn("Ngày duyệt", format="DD/MM/YYYY HH:mm"),
}
ORDER = [
    "Số costsheet", "Phiên bản", "Trạng thái", "Cần điều chỉnh", "Ngày tính giá", "Sales", "Team", "Khách hàng", "Thị trường",
    "Loại đơn", "OC", "Mã vải", "Hình thức bán", "Giá mộc mua ngoài (VND/m)", "Nhà máy nhuộm", "Loại giá", "Số mét", "Giá bán (VND/m)",
    "Giá bán (USD/m)", "Giá vốn (VND/m)", "F&I (VND/m)", "GP%", "OP%", "Cảnh báo", "Người duyệt", "Ngày duyệt",
]  # fmt: skip


class CostsheetListPage(WovenPage):
    title = "Danh sách costsheet · Costsheet list"
    icon = "📋"
    menu_group = "Sales"
    description = "Lọc, xem mọi costsheet được phép xem; tạo mới và xuất Excel."

    def render(self) -> None:
        show_flash(self.state)
        feature = gateway.open(WovenCostingController)
        options = feature.get_costsheet_options(EmptyRequest())
        request = self._filters(options)
        data = feature.list_costsheets(request)
        k = data.kpis
        stat_row(
            [
                ("Số phiếu", format_number(k.total)),
                ("Chờ duyệt", format_number(k.pending)),
                ("Đã duyệt", format_number(k.approved)),
                ("Đã chốt đơn", format_number(k.closed)),
                ("Dưới ngưỡng GP/OP", format_number(k.below_threshold)),
                ("Độ co thấp / bằng 0", format_number(k.low_shrinkage)),
                ("OC trùng", format_number(k.duplicate_oc)),  # BR-176 (2026-12-09)
            ]
        )
        picked = data_table(
            [self._row(r) for r in data.rows],
            column_config=COLUMNS,
            column_order=ORDER,
            selection="single",
            key=self.key("grid"),
            empty_message="Chưa có costsheet nào phù hợp bộ lọc.",
        )
        can_create = has_any(RoleCode.SALES.value, RoleCode.TRUONG_TEAM.value, RoleCode.SO.value)
        with st.container(horizontal=True, gap="small"):
            create = st.button(
                "Tạo costsheet",
                type="primary",
                icon=":material/add:",
                key=self.key("new"),
                disabled=not can_create,
                help=None if can_create else "Chỉ Sales / Trưởng team / Phòng SO lập costsheet.",
            )
            open_ = st.button(
                "Mở phiếu đã chọn", icon=":material/folder_open:", key=self.key("open"), disabled=not picked
            )
            download_button(
                lambda: feature.export_costsheets(request),
                label="Xuất Excel",
                key=self.key("export"),
                file_name=f"danh-sach-costsheet-{date.today():%Y%m%d}.xlsx",
            )
        if create:
            new_costsheet(self)
        if open_ and picked:
            open_costsheet(self, str(picked[0]["id"]))
        if can_create:
            self._excel_import(feature, options)

    # ---- UC-69 / UC-70 (2026-12-02) -------------------------------------------------------------------------------
    def _excel_import(self, feature: WovenCostingController, options: Any) -> None:
        preview = self.state.get(IMPORT_PREVIEW)
        busy = self.state.get(BATCH) is not None or self.state.get(BATCH_RESULT) is not None
        with st.expander("📥 Tải costsheet từ Excel", expanded=preview is not None or busy):
            st.caption(
                "Chọn 1–30 file tính giá Sales đã điền (mẫu HCM hoặc TCDN năm 2025–2026). App tự đọc, tự xác định Se / "
                "Hồ / cone, tính lại giá theo app và so với file. Phiếu tạo ra ở trạng thái Nháp."
            )
            uploaded = st.file_uploader(
                "File tính giá (.xlsm / .xlsx)", type=["xlsm", "xlsx"], accept_multiple_files=True,
                key=self.key(f"xl_files.{self.state.get(UPLOAD_REV, 0)}"),
                help="Chọn 1–30 file tính giá (.xlsm / .xlsx).",
            )  # fmt: skip
            files = [UploadedFileDTO(filename=u.name, content=u.getvalue(), mime_type=u.type) for u in uploaded or []]
            if len(files) > 1 or (not files and self.state.get(BATCH_RESULT) is not None):  # BR-183: UC-103 / UC-104
                self.state.pop(IMPORT_PREVIEW)
                batch_import(self, feature, options, files)
                return
            self.state.pop(BATCH)
            file = files[0] if files else None
            key = (file.filename, len(file.content)) if file else None
            price_key = self.key("xl_price_type")
            pending = self.state.get(PRICE_FROM_FILE)
            if pending is not None:  # BR-185: the box shows the price type of the file, sales may change it
                raw_st.session_state[price_key] = pending
                self.state.pop(PRICE_FROM_FILE)
            price_type = st.selectbox("Loại giá", enum_values(PriceType), key=price_key,
                                      help="App điền theo ô F&I của file khi kiểm tra: trống / 0 là FOB, lớn hơn 0 là "
                                           "CIF. Đổi được nếu sai.")  # fmt: skip
            sheets = self.state.get(IMPORT_SHEETS)
            # fix 2026-12-08: own name - "options" (the lists of the app) is still needed by the customer box below
            sheet_choices = sheets[1] if sheets is not None and sheets[0] == key else []
            sheet = (
                st.selectbox("Trang tính giá", sheet_choices, key=self.key("xl_sheet"),
                             help="File có nhiều trang tính giá: chọn trang cần tải.")
                if len(sheet_choices) > 1 else ""
            )  # fmt: skip
            if preview is not None and preview[0] != (key, price_type, sheet):
                self.state.pop(IMPORT_PREVIEW)
                preview = None
            result: CostsheetImportResponse | None = preview[1] if preview is not None else None
            customer = ""
            if result is not None and result.customer_missing and not result.errors:  # BR-161 (2026-12-08)
                if result.file_customer:
                    st.caption(
                        f'Khách hàng trong file "{result.file_customer}" chưa có trong danh mục: chọn khách hàng.'
                    )
                else:
                    st.caption("File chưa ghi khách hàng: chọn khách hàng trước khi tạo phiếu.")
                customer = customer_box(self, feature, options, current="", key=self.key("xl_customer"),
                                        can_add=True) or ""  # fmt: skip
            choice = HeaderChoiceDTO()
            stale = False
            if result is not None and not result.errors and result.template is not None:  # BR-242, BR-245 (2026-12-30)
                choice = header_choice(result, self.key("xl_choice"), preview[2])
                stale = choice != preview[2]
            ready = result is not None and not result.errors and result.template is not None
            ready = ready and not result.needs and not stale and bool(customer or result.customer_name)
            if stale:
                st.caption('Bạn vừa đổi thông tin đơn: bấm "Kiểm tra file" để app tính lại.')
            with st.container(horizontal=True, gap="small"):
                check = st.button("Kiểm tra file", icon=":material/fact_check:", disabled=file is None,
                                  key=self.key("xl_check"))  # fmt: skip
                create = st.button("Tạo phiếu nháp", type="primary", icon=":material/note_add:",
                                   disabled=not ready, key=self.key("xl_create"))  # fmt: skip
            if file is None:
                return
            from_file = self.state.get(PRICE_READ_FOR) != (key, sheet)  # BR-185: first check of this file / sheet
            request = CostsheetFileRequest(file=file, price_type=PriceType(price_type), sheet_name=sheet or "",
                                           customer_name=customer, auto_price_type=from_file, as_draft=True,
                                           choice=choice)  # fmt: skip
            if check:
                checked = attempt(lambda: feature.preview_costsheet_import(request))
                if checked is not None:
                    self.state.set(IMPORT_SHEETS, (key, checked.sheet_options))
                    # sales must choose a sheet: the choice box shows the first one next, keep the message for it
                    shown = sheet or (checked.sheet_options[0] if len(checked.sheet_options) > 1 else "")
                    if from_file and checked.template is not None and checked.price_type is not None:
                        price_type = checked.price_type.value
                        self.state.set(PRICE_FROM_FILE, price_type)
                        self.state.set(PRICE_READ_FOR, (key, sheet))
                    self.state.set(IMPORT_PREVIEW, ((key, price_type, shown), checked, choice))
                    st.rerun()
            if create and ready:
                made = attempt(lambda: feature.create_costsheet_from_excel(request))
                if made is not None:
                    self.state.pop(IMPORT_PREVIEW)
                    set_flash(self.state, made.message)
                    open_costsheet(self, made.costsheet_id)
            if result is not None:
                self._import_result(feature, result, customer)

    def _import_result(self, feature: WovenCostingController, r: CostsheetImportResponse, chosen: str = "") -> None:
        if r.errors:
            st.error(r.message, icon="⛔")
            data_table([{"STT": i, "Lỗi trong file": e} for i, e in enumerate(r.errors, 1)], key=self.key("xl_errors"))
            return
        if r.needs or r.adjustments:  # BR-242 (2026-12-30)
            st.warning(r.message, icon="🟡")
        else:
            st.info(r.message, icon="ℹ️")
        if r.adjustments:
            st.markdown(f"**Sẽ cần điều chỉnh trên phiếu ({len(r.adjustments)} mục)**")
            adjust_table(r.adjustments, self.key("xl_adjust"), job=r.sale_form == SaleForm.WEAVING_JOB.value)
        name_pairs_box(self, feature, r, self.key("xl_names"), is_so=has_any(RoleCode.SO.value))
        if r.needs:
            return
        stat_row(
            [
                ("Nhà máy nhuộm", r.template.value if r.template else ""),
                ("Khách hàng", chosen or r.customer_name or "(chọn ở trên)"),
                ("Mã vải", r.tcfno),
                ("Số mét", format_number(r.order_meters)),
                ("Hình thức bán", r.sale_form),
                ("Điểm bất thường", format_number(len(r.anomalies))),
            ]
        )
        st.markdown("**So sánh Excel – App**")
        compare_table(r.compare_rows, self.key("xl_compare"))
        st.markdown("**Điểm bất thường** (phiếu dùng số app tự xác định; tham số lấy theo file)")
        anomaly_table(r.anomalies, self.key("xl_anomalies"))
        with st.expander("Sợi, Se, cone, công đoạn nhuộm app đọc / xác định"):
            data_table(
                [{"Hướng": y.direction, "Tên sợi": y.yarn_name, "Tỷ lệ %": to_pct(y.ratio),
                  "Giá (đ/kg)": num(y.price_vnd), "Sợi cặn %": to_pct(y.waste_rate),
                  "Thuế %": to_pct(y.tax_rate),
                  "Se": "Có" if y.is_twisted else "", "Hồ": "Có" if y.is_sized else ""} for y in r.yarns],
                key=self.key("xl_yarns"),
            )  # fmt: skip
            data_table(
                [{"Se": t.direction, "Hệ sợi": t.fiber_system, "Chi số": t.count, "Độ săn": t.twist,
                  "SL (kg)": num(t.quantity_kg)} for t in r.twists],
                key=self.key("xl_twists"), empty_message="Không có dòng Se.",
            )  # fmt: skip
            data_table(
                [{"Cone": c.count, "SL (kg)": num(c.quantity_kg)} for c in r.cones],
                key=self.key("xl_cones"), empty_message="Không có cone.",
            )  # fmt: skip
            if r.dyeing_stages:
                st.caption("Công đoạn nhuộm: " + ", ".join(r.dyeing_stages))

    def _filters(self, options: Any) -> ListCostsheetsRequest:
        today = date.today()
        with panel("Bộ lọc", icon="🔎"):
            c1, c2 = st.columns([2, 3])
            keyword = c1.text_input(
                "Từ khóa",
                placeholder="Số costsheet, mã vải, OC, style",
                key=self.key("keyword"),
                persist_state="session",
            )
            statuses = c2.multiselect(
                "Trạng thái",
                enum_values(CostsheetStatus),
                default=[s.value for s in CostsheetStatus if s != CostsheetStatus.DA_THAY_THE],
                key=self.key("statuses"),
                persist_state="session",
            )
            cols = st.columns(6)
            team = cols[0].selectbox(
                "Team",
                options.teams,
                index=None,
                placeholder="Tất cả",
                key=self.key("team"),
                persist_state="session",
                format_func=team_text,  # BR-188: "DET" shown "Dệt"
            )
            users = {u.username: u.name for u in options.sales_users}
            sales = cols[1].selectbox(
                "Sales",
                list(users),
                index=None,
                format_func=lambda u: users.get(u, u),
                placeholder="Tất cả",
                key=self.key("sales"),
                persist_state="session",
            )
            customer = cols[2].selectbox(
                "Khách hàng",
                [c.name for c in options.customers],
                index=None,
                placeholder="Tất cả",
                key=self.key("customer"),
                persist_state="session",
            )
            selects: dict[str, Any] = {}
            for col, (name, label, enum_cls) in zip(
                cols[3:],
                (("dye_plant", "Nhà máy nhuộm", DyePlant), ("order_type", "Loại đơn", OrderType),
                 ("price_type", "Loại giá", PriceType)),
                strict=True,
            ):  # fmt: skip
                selects[name] = col.selectbox(
                    label,
                    enum_values(enum_cls),
                    index=None,
                    placeholder="Tất cả",
                    key=self.key(name),
                    persist_state="session",
                )
            c1, c2, c3, c4, c5 = st.columns([2, 1, 1, 1, 1], vertical_alignment="bottom")
            dates = c1.date_input(
                "Ngày tính giá (từ - đến)",
                value=(today - timedelta(days=RECENT_DAYS), today),
                format="DD/MM/YYYY",
                key=self.key("dates"),
                persist_state="session",
            )
            latest = c2.toggle("Chỉ phiên bản mới nhất", value=True, key=self.key("latest"), persist_state="session")
            below = c3.toggle("Chỉ dưới ngưỡng GP/OP", value=False, key=self.key("below"), persist_state="session")
            duplicate = c4.toggle(
                "OC trùng",
                value=False,
                key=self.key("dup_oc"),
                persist_state="session",
                help="Chỉ hiện các costsheet có Số OC đang nằm ở costsheet khác.",
            )  # BR-176
            to_adjust = c5.toggle(
                "Còn mục cần điều chỉnh", value=False, key=self.key("to_adjust"), persist_state="session",
                help="Phiếu tạo từ file Excel còn chỗ phải sửa trước khi gửi duyệt.",
            )  # BR-244 (2026-12-30)  # fmt: skip
        date_list = list(dates) if isinstance(dates, (tuple, list)) else [dates]
        date_from = date_list[0] if date_list else None
        date_to = date_list[1] if len(date_list) > 1 else date_from
        return ListCostsheetsRequest(
            keyword=(keyword or "").strip(),
            statuses=statuses,
            team=team,
            sales_username=sales,
            customer_name=customer,
            date_from=date_from,
            date_to=date_to,
            latest_only=latest,
            below_threshold_only=below,
            duplicate_oc_only=duplicate,
            to_adjust_only=to_adjust,
            **selects,
        )

    @staticmethod
    def _row(r: Any) -> dict[str, Any]:
        return {
            "id": r.id,
            "Số costsheet": r.costsheet_no,
            "Phiên bản": r.version,
            "Trạng thái": [text(r.status)],
            "Cần điều chỉnh": f"🟡 {r.to_adjust}" if r.to_adjust else "",
            "Ngày tính giá": r.costing_date,
            "Sales": r.sales_name,
            "Team": team_text(r.team),
            "Khách hàng": r.customer_name,
            "Thị trường": text(r.market),
            "Loại đơn": text(r.order_type),
            "OC": r.oc_no,
            "Mã vải": r.tcfno,
            "Hình thức bán": text(r.sale_form),
            "Giá mộc mua ngoài (VND/m)": num(r.greige_buy_price) if r.greige_buy_price else None,
            "Nhà máy nhuộm": text(r.dye_plant),
            "Loại giá": text(r.price_type),
            "Số mét": num(r.order_meters),
            "Giá bán (VND/m)": num(r.sell_price_vnd),
            "Giá bán (USD/m)": num(r.sell_price_usd),
            "Giá vốn (VND/m)": num(r.cogs_vnd),
            "F&I (VND/m)": num(r.freight_insurance),
            "GP%": to_pct(r.gp_pct),
            "OP%": to_pct(r.op_pct),
            "Cảnh báo": r.warning_text,
            "Người duyệt": r.approved_by_name,
            "Ngày duyệt": local_dt(r.approved_at),
        }
