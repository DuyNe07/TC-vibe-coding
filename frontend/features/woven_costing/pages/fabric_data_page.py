"""Screen 4 - Dữ liệu mã vải: tải Peace / WFX, tra cứu, nhập nhanh mã vải và in nhãn (UC-01..UC-04, UC-26, UC-39)."""

from datetime import date
from typing import Any

from backend.core.base import EmptyRequest
from backend.core.gateway import gateway
from backend.features.woven_costing import WovenCostingController
from backend.features.woven_costing.dto.common_dto import (
    FabricSource,
    ImportResult,
    RoleCode,
    StandardStatus,
)
from backend.features.woven_costing.dto.fabric_dto import PreviewFabricImportRequest, SearchFabricsRequest
from backend.features.woven_costing.dto.standard_dto import ExportFabricDifferencesRequest
from frontend.features.woven_costing.components.dialogs import confirm_dialog
from frontend.features.woven_costing.components.errors import attempt
from frontend.features.woven_costing.components.fabric_form import fabric_dialog
from frontend.features.woven_costing.components.fabric_sources import compare_specs, compare_yarns, source_badge
from frontend.features.woven_costing.components.fabric_view import spec_table, yarn_table
from frontend.features.woven_costing.components.flash import show_flash
from frontend.features.woven_costing.components.i18n import (
    data_table,
    download_button,
    format_number,
    panel,
    st,
    stat_row,
)
from frontend.features.woven_costing.components.label_dialog import label_dialog
from frontend.features.woven_costing.components.labels import enum_values, num, pct_text, text, to_pct
from frontend.features.woven_costing.components.multi_upload import multi_file_upload
from frontend.features.woven_costing.components.numbers import local_dt
from frontend.features.woven_costing.components.roles import has_any
from frontend.features.woven_costing.components.standard_source import (
    GRID_REV,
    open_caption,
    standard_buttons,
    standard_cells,
    standard_history,
    yarn_names_tab,
)
from frontend.features.woven_costing.components.woven_page import WovenPage

ALL = "Tất cả"
BOTH = "Có cả hai nguồn"  # 2026-12-30 (BR-230)
WFX_MISSING = "WFX thiếu số"
DIFFERENT_YARNS = "Hai nguồn khác sợi"  # BR-238
NAMES_TAB = "Tên sợi tương đương"
SHOWN_RESULTS = {ImportResult.NEW.value, ImportResult.CHANGED.value, ImportResult.ERROR.value}
PREVIEW = "fab.preview"


class FabricDataPage(WovenPage):
    title = "Dữ liệu mã vải · Fabric data"
    icon = "🧶"
    slug = "ma-vai"
    menu_group = "Phòng SO · SO department"
    description = "Tải dữ liệu vải Peace / WFX, tra cứu, nhập nhanh mã vải và in nhãn."

    def render(self) -> None:
        show_flash(self.state)
        feature = gateway.open(WovenCostingController)
        is_so = has_any(RoleCode.SO.value)
        labels = ["Tải Peace/WFX"] if is_so else []
        labels += ["Tra cứu & nhập tay", NAMES_TAB]
        tabs = st.tabs(labels, key=self.key(f"tabs.{len(labels)}"), on_change="rerun")
        if is_so:
            with tabs[0]:
                if tabs[0].open:
                    self._import_tab(feature)
        with tabs[-2]:
            if tabs[-2].open:
                self._search_tab(feature)
        with tabs[-1]:  # UC-116, UC-117 (2026-12-30)
            if tabs[-1].open:
                yarn_names_tab(self, feature, is_so=is_so)

    # ---- Tải Peace/WFX (SO) -------------------------------------------------------------------------------------
    def _import_tab(self, feature: WovenCostingController) -> None:
        with panel(
            "Chọn file",
            icon="📤",
            description="Chọn 1-4 file: Peace Weaving control, Peace TCFNO STANDARD, WFX Weaving_Control_Report, "
            "WFX TCFNO_Standard_Report (.xlsx / .xls).",
        ):
            files = multi_file_upload("File dữ liệu vải", types=[".xlsx", ".xls"], key=self.key("files"))
            check = st.button(
                "Kiểm tra", type="primary", icon=":material/fact_check:", disabled=not files, key=self.key("check")
            )
        names = sorted(f.filename for f in files)
        preview = self.state.get(PREVIEW)
        if preview is not None and sorted(preview.file_names) != names:
            self.state.pop(PREVIEW)
            preview = None
        if check and files:
            preview = attempt(lambda: feature.preview_fabric_import(PreviewFabricImportRequest(files=files)))
            if preview is not None:
                self.state.set(PREVIEW, preview)
        if preview is not None:
            self._preview(feature, preview, files)
        with panel("5 lần cập nhật gần nhất", icon="🕘"):
            logs = feature.list_fabric_imports(EmptyRequest())
            data_table(
                [
                    {
                        "Thời điểm": local_dt(r.imported_at),
                        "Người tải": r.imported_by,
                        "Tên file": r.file_names,
                        "Mới": r.new_count,
                        "Thay đổi": r.changed_count,
                        "Không đổi": r.unchanged_count,
                        "Thiếu sợi": r.missing_yarn_count,
                        "Lỗi": r.error_count,
                    }
                    for r in logs.rows
                ],
                column_config={"Thời điểm": st.column_config.DatetimeColumn("Thời điểm", format="DD/MM/YYYY HH:mm")},
                empty_message="Chưa có lần cập nhật nào.",
            )

    def _preview(self, feature: WovenCostingController, p: Any, files: list[Any]) -> None:
        with panel("Kết quả kiểm tra", icon="🔍"):
            if p.file_counts:
                st.caption(" · ".join(f"{c.file_name} ({c.kind}): {format_number(c.count)} mã" for c in p.file_counts))
            stat_row(
                [
                    ("Mới", format_number(p.new_count)),
                    ("Thay đổi", format_number(p.changed_count)),
                    ("Không đổi", format_number(p.unchanged_count)),
                    ("Thiếu sợi", format_number(p.missing_yarn_count)),
                    ("Lỗi", format_number(p.error_count)),
                ]
            )
            data_table(  # BR-230 (2026-12-30): each source has its own counts
                [
                    {"Nguồn": text(c.source), "Mới": c.new_count, "Thay đổi": c.changed_count,
                     "Không đổi": c.unchanged_count, "Thiếu sợi": c.missing_yarn_count}
                    for c in p.source_counts
                ]
            )  # fmt: skip
            only = st.toggle("Chỉ hiện mã mới / thay đổi / lỗi", value=True, key=self.key("only_changes"))
            rows = [r for r in p.rows if not only or text(r.result) in SHOWN_RESULTS]
            data_table(
                [
                    {"Mã vải": r.tcfno, "Tên vải": r.fabric_name, "Nguồn": r.source, "Kết quả": text(r.result),
                     "Lý do": r.reason}
                    for r in rows
                ],
                empty_message="Không có mã mới / thay đổi / lỗi.",
            )  # fmt: skip
            count = p.save_count
            if st.button(
                f"Lưu {count} mã", type="primary", icon=":material/save:", disabled=count == 0, key=self.key("save")
            ):
                confirm_dialog(
                    self.state,
                    self.key("save_dialog"),
                    "Lưu dữ liệu vải",
                    f"Lưu {p.new_count} mã mới và cập nhật {p.changed_count} mã? "
                    "Mã đang lưu nhưng không có trong file được giữ nguyên.",
                    "Lưu",
                    lambda _: (feature.save_fabric_import(PreviewFabricImportRequest(files=files)).message, []),
                    on_done=lambda: self.state.pop(PREVIEW),
                )

    # ---- Tra cứu & nhập tay -------------------------------------------------------------------------------------
    def _search_tab(self, feature: WovenCostingController) -> None:
        can_edit = has_any(RoleCode.SO.value, RoleCode.PD.value)
        with panel("Bộ lọc", icon="🔎"):
            c1, c2, c4, c3 = st.columns([3, 2, 2, 1], vertical_alignment="bottom")
            keyword = c1.text_input(
                "Từ khóa", placeholder="Mã vải hoặc tên vải", key=self.key("keyword"), persist_state="session"
            )
            with c2:
                source = st.selectbox(  # a list since 2026-12-30: six choices do not fit side by side
                    "Nguồn",
                    [ALL, *enum_values(FabricSource), BOTH, WFX_MISSING, DIFFERENT_YARNS],
                    index=0,
                    key=self.key("source_choice"),
                    persist_state="session",
                )
            status = c4.selectbox(  # UC-118 (2026-12-30)
                "Tình trạng nguồn chuẩn", enum_values(StandardStatus), index=None, placeholder="Tất cả",
                key=self.key("standard_status"), persist_state="session",
            )  # fmt: skip
            missing = c3.toggle("Chỉ mã thiếu sợi", key=self.key("missing"), persist_state="session")
        base = {
            "keyword": (keyword or "").strip(),
            "source": None if source in (None, ALL, BOTH, WFX_MISSING, DIFFERENT_YARNS) else source,
            "both_sources_only": source == BOTH,
            "wfx_missing_only": source == WFX_MISSING,
            "missing_yarn_only": missing,
            "different_yarns_only": source == DIFFERENT_YARNS,
            "standard_status": status,
        }
        data = feature.search_fabrics(SearchFabricsRequest(**base))
        stat_row([("Số mã", format_number(data.total))])
        if data.not_loaded:
            names = " / ".join(text(s) for s in data.not_loaded)
            st.warning(f"Chưa có dữ liệu {names} lưu riêng. Hãy tải lại file {names}.", icon="⚠️")
        open_caption(data.open_count)
        by_code = {r.tcfno: r for r in data.rows}
        picked = data_table(
            [
                {
                    "Mã vải": r.tcfno,
                    "Nguồn": r.sources,
                    **standard_cells(r),
                    "Tên vải": r.fabric_name,
                    "Khổ mộc": num(r.greige_width_cm),
                    "Mật độ dọc mộc": num(r.greige_warp_density),
                    "Mật độ ngang mộc": num(r.greige_weft_density),
                    "g/m mộc": num(r.greige_g_per_m),
                    "Khổ TP": num(r.finished_width_cm),
                    "g/m TP": num(r.finished_g_per_m),
                    "Độ co (%)": to_pct(r.shrinkage),
                    "Độ co mắc (%)": to_pct(r.warping_loss_rate),
                    "Ngày tạo": r.created_date,
                    "Cập nhật lúc": local_dt(r.updated_at),
                }
                for r in data.rows
            ],
            column_config={
                "Độ co (%)": st.column_config.NumberColumn("Độ co (%)", format="%.2f"),
                "Độ co mắc (%)": st.column_config.NumberColumn("Độ co mắc (%)", format="%.2f"),
                "Lệch định mức (%)": st.column_config.NumberColumn("Lệch định mức (%)", format="%.2f"),
                "Tình trạng": st.column_config.TextColumn("Tình trạng", width="medium"),
                "Ngày tạo": st.column_config.DateColumn("Ngày tạo", format="DD/MM/YYYY"),
                "Cập nhật lúc": st.column_config.DatetimeColumn("Cập nhật lúc", format="DD/MM/YYYY HH:mm"),
            },
            selection="multi" if can_edit else "single",  # UC-118: several codes decided at once
            key=self.key(f"grid.{self.state.get(GRID_REV, 0)}"),
            empty_message="Không tìm thấy mã vải.",
        )
        if can_edit:
            st.caption("Tick 1 mã để xem hai nguồn cạnh nhau; tick một hay nhiều mã rồi bấm Chốt WFX hoặc Chốt Peace.")
            with st.container(horizontal=True, gap="small"):
                standard_buttons(self, feature, [by_code[str(p["Mã vải"])] for p in picked])
                if source == DIFFERENT_YARNS:
                    download_button(
                        lambda: feature.export_fabric_differences(
                            ExportFabricDifferencesRequest(keyword=str(base["keyword"]))
                        ),
                        label="Xuất danh sách khác sợi",
                        key=self.key("export_differences"),
                        file_name=f"ma-vai-khac-soi-{date.today():%Y%m%d}.xlsx",
                    )
        tcfno = str(picked[0]["Mã vải"]) if len(picked) == 1 else None
        chosen = feature.search_fabrics(SearchFabricsRequest(**base, selected_tcfno=tcfno)) if tcfno else None
        details = chosen.details if chosen else []
        detail = chosen.detail if chosen else None
        with st.container(horizontal=True, gap="small", vertical_alignment="bottom"):
            if can_edit and detail is not None and len(details) > 1:  # UC-03 (2026-12-30): which set "Sửa" opens
                wanted = st.segmented_control(
                    "Bộ cần sửa", [text(d.source) for d in details], default=text(detail.source), required=True,
                    key=self.key(f"edit_source.{tcfno}"),
                )  # fmt: skip
                detail = next((d for d in details if text(d.source) == wanted), detail)
            add = can_edit and st.button("Thêm mã vải", icon=":material/add:", key=self.key("add"))
            edit = can_edit and st.button("Sửa", icon=":material/edit:", key=self.key("edit"), disabled=detail is None)
            label = st.button("In nhãn", icon=":material/print:", key=self.key("label"))
        if add:
            fabric_dialog(self, feature, None)
        if edit and detail is not None:
            fabric_dialog(self, feature, detail)
        if label:
            label_dialog(feature, [tcfno] if tcfno else [], self.key(f"label.{tcfno or 'none'}"))
        if detail is None or chosen is None:
            st.caption("Chọn 1 mã vải trong bảng để xem thông số và các dòng sợi.")
            return
        with panel(f"{detail.tcfno} - {detail.fabric_name}", icon="📄"):
            with st.container(horizontal=True, gap="small"):
                for d in details:
                    source_badge(d.source)
                st.caption(f"Độ co mắc: {pct_text(detail.warping_loss_rate)}")
            if len(details) > 1:  # BR-230 (2026-12-30): WFX and Peace side by side
                st.caption("🟡 = hai nguồn khác nhau.")
                compare_specs(chosen.source_specs)
                compare_yarns(chosen.source_yarns)
                standard_history(chosen.standard_history, self.key(f"standard_history.{tcfno}"))
                for d in details:
                    with st.expander(f"Chi tiết {text(d.source)}"):
                        spec_table(d)
                        if d.remark:
                            st.caption(f"Remark: {d.remark}")
                        yarn_table(d.yarns, full=True, empty_message="Mã vải chưa có dòng sợi.")
                return
            spec_table(detail)
            if detail.remark:
                st.caption(f"Remark: {detail.remark}")
            yarn_table(detail.yarns, full=True, empty_message="Mã vải chưa có dòng sợi.")
