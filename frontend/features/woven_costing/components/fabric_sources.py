"""WFX and Peace side by side (2026-12-30): badge, reason, comparison tables and the "Đổi nguồn mã vải" window."""

from collections.abc import Sequence
from typing import Any

from backend.features.woven_costing import WovenCostingController
from backend.features.woven_costing.dto.common_dto import FabricSource
from backend.features.woven_costing.dto.costsheet_dto import (
    ChangeFabricSourceRequest,
    CostsheetResponse,
    FabricSourceCompareResponse,
)
from backend.features.woven_costing.dto.fabric_dto import SourceSpecRowDTO, SourceYarnRowDTO
from backend.features.woven_costing.dto.standard_dto import SourceStatusRequest
from frontend.core.base_page import BasePage
from frontend.features.woven_costing.components.costsheet_request import build_input_request
from frontend.features.woven_costing.components.dialogs import ActionResult, confirm_dialog
from frontend.features.woven_costing.components.errors import attempt
from frontend.features.woven_costing.components.i18n import data_table, format_number, st
from frontend.features.woven_costing.components.labels import num, pct_text, text, to_pct
from frontend.features.woven_costing.components.working import replace_working

SOURCE_CHOICES = [FabricSource.WFX.value, FabricSource.PEACE.value]
SOURCE_COLORS = {FabricSource.WFX.value: "green", FabricSource.PEACE.value: "orange"}
CHANGE_SOURCE = "cs.change_source"  # the button beside "Mã vải" was clicked: the window opens once the cells are read
DIFFERENT = "🟡"


def source_badge(source: Any) -> None:
    name = text(source)
    st.badge(name, color=SOURCE_COLORS.get(name, "gray"))


def source_line(page: BasePage, w: CostsheetResponse, key: str) -> None:
    """Under "Mã vải": the source in use and the button of UC-114."""
    if w.fabric is None or not w.fabric.tcfno:
        return
    with st.container(horizontal=True, gap="small", vertical_alignment="center"):
        source_badge(w.fabric.source)
        if w.standard_source is not None and w.standard_source == w.fabric.source:
            st.badge("Nguồn chuẩn", color="blue", icon=":material/task_alt:")  # BR-241 (2026-12-30)
        follow = w.standard_source is not None and w.standard_source == w.other_fabric_source
        label = "Cập nhật theo nguồn chuẩn" if follow else f"Đổi sang {text(w.other_fabric_source)}"
        if w.other_fabric_source is not None and st.button(label, icon=":material/swap_horiz:", key=key):
            page.state.set(CHANGE_SOURCE, True)


def source_notes(w: CostsheetResponse) -> None:
    """Yellow strip: why the source is not WFX (BR-231, BR-234) and the reminder of BR-233."""
    for note in (w.fabric_source_note, w.fabric_source_reminder):
        if note:
            st.warning(note, icon="⚠️")


def standard_note(feature: WovenCostingController, w: CostsheetResponse) -> None:
    """BR-241 c, d (2026-12-30): undecided code with the cost of both sources, or a draft not on the standard source;
    the approver sees it too. Numbers of the saved costsheet."""
    if not w.id or w.fabric is None:
        return
    seen = attempt(lambda: feature.get_source_status(SourceStatusRequest(costsheet_id=str(w.id))))
    if seen is not None and seen.note:
        st.warning(seen.note, icon="🟡")
        if seen.costs:
            gps = ", ".join(f"{text(c.source)} {pct_text(c.gp_pct)}" for c in seen.costs if c.calculated)
            st.caption(f"GP% theo từng nguồn: {gps}. Tính theo lần lưu gần nhất; SO / PD chốt ở trang Dữ liệu mã vải.")


def compare_specs(rows: Sequence[SourceSpecRowDTO]) -> None:
    data_table(
        [
            {"Thông số": r.label, "WFX": num(r.wfx), "Peace": num(r.peace), "Lệch": DIFFERENT if r.different else ""}
            for r in rows
        ],
        column_config={
            "WFX": st.column_config.NumberColumn("WFX", format="localized"),
            "Peace": st.column_config.NumberColumn("Peace", format="localized"),
            "Lệch": st.column_config.TextColumn("Lệch", width="small"),
        },
    )


def compare_yarns(rows: Sequence[SourceYarnRowDTO]) -> None:
    data_table(
        [
            {
                "Hướng": text(r.direction),
                "STT": r.seq,
                "Sợi WFX": r.wfx,
                "Tỷ lệ WFX (%)": to_pct(r.wfx_ratio),
                "Sợi Peace": r.peace,
                "Tỷ lệ Peace (%)": to_pct(r.peace_ratio),
                "Lệch": DIFFERENT if r.different else "",
            }
            for r in rows
        ],
        column_config={
            "STT": st.column_config.NumberColumn("STT", width="small"),
            "Tỷ lệ WFX (%)": st.column_config.NumberColumn("Tỷ lệ WFX (%)", format="%.2f"),
            "Tỷ lệ Peace (%)": st.column_config.NumberColumn("Tỷ lệ Peace (%)", format="%.2f"),
            "Lệch": st.column_config.TextColumn("Lệch", width="small"),
        },
        empty_message="Chưa có dòng sợi.",
    )


def _results(c: FabricSourceCompareResponse) -> None:
    costs = [format_number(round(r.unit_cost_vnd)) for r in (c.before, c.after)]
    rows = (
        ("Nguồn", text(c.before.source), text(c.after.source)),
        ("Độ co", pct_text(c.before.shrinkage), pct_text(c.after.shrinkage)),
        ("Giá vốn (VND/m)", costs[0], costs[1]),
        ("GP%", pct_text(c.before.gp_pct), pct_text(c.after.gp_pct)),
    )
    data_table([{"Kết quả": name, "Trước": before, "Sau khi đổi": after} for name, before, after in rows])


def change_source_dialog(
    page: BasePage, feature: WovenCostingController, w: CostsheetResponse, values: dict[str, Any]
) -> None:
    """UC-114: compare both sources (nothing stored), then change on "Xác nhận đổi nguồn"."""
    if w.other_fabric_source is None or not w.id:
        return
    request = ChangeFabricSourceRequest(
        costsheet_id=w.id,
        source=w.other_fabric_source,
        input=build_input_request(w, values),
        data_stamp=w.data_stamp,
    )
    compared = attempt(lambda: feature.compare_fabric_source(request))
    if compared is None:
        return

    def tables() -> None:
        _results(compared)
        compare_specs(compared.specs)
        compare_yarns(compared.yarns)

    def change(_: str | None) -> ActionResult:
        response = feature.change_fabric_source(request)
        replace_working(page.state, response)
        return response.message, []

    before, after = text(compared.before.source), text(compared.after.source)
    notes = []
    if compared.after.missing:
        notes.append(f"{after} thiếu {', '.join(compared.after.missing)}. Giá sau khi đổi không đúng hoặc không tính được.")
    if compared.after.unpriced:
        names = ", ".join(dict.fromkeys(compared.after.unpriced))
        notes.append(f"Chưa đủ giá sợi. Sau khi đổi, hãy nhập giá cho: {names}.")
    confirm_dialog(
        page.state,
        page.key(f"change_source.{w.id}"),
        "Đổi nguồn mã vải",
        f"Đổi mã vải {compared.tcfno} từ {before} sang {after}? Các số khác bạn đã nhập được giữ nguyên, phiếu được "
        "tính lại và lưu.",
        "Xác nhận đổi nguồn",
        change,
        notes=notes,
        table=tables,
    )
