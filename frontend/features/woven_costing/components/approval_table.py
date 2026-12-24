"""2026-12-24 approval tables of Screen 3 and the low GP window of Screens 2, 3, 8 (UC-109, UC-110)."""

from collections.abc import Callable, Sequence
from typing import Any

from backend.features.woven_costing import WovenCostingController
from backend.features.woven_costing.dto.costsheet_dto import CostsheetResponse
from backend.features.woven_costing.dto.dyeing_job_dto import DyeingJobResponse
from backend.features.woven_costing.dto.list_dto import (
    ApprovalFilter,
    AverageApprovalsRequest,
    FilterApprovalsRequest,
    TaskRowDTO,
)
from frontend.core.base_page import BasePage
from frontend.core.session_state import SessionState
from frontend.features.woven_costing.components.dialogs import ActionResult, confirm_dialog
from frontend.features.woven_costing.components.i18n import data_table, format_datetime, format_number, st, stat_row
from frontend.features.woven_costing.components.labels import pct_text, team_text, to_pct

NO_MATCH = "Không có phiếu nào khớp bộ lọc."


# ---- UC-109 --------------------------------------------------------------------------------------------------------
def filtered_rows(
    page: BasePage, feature: WovenCostingController, code: str, rows: list[TaskRowDTO], name_label: str
) -> tuple[list[TaskRowDTO], str]:
    """The four filter cells; returns the rows left and the key of the table (a new one when a filter or
    the list changes, so every tick is taken off: only rows the user ticked are approved)."""
    sales = sorted({r.sales_name for r in rows if r.sales_name})
    teams = sorted({r.team for r in rows if r.team})
    c1, c2, c3, c4 = st.columns(4)
    # the lists are part of the key: a person who left the table is never kept as a hidden choice
    wanted = ApprovalFilter(
        sales=c1.multiselect("Sales", sales, key=page.key(f"filter.{code}.sales.{'|'.join(sales)}"),
                             placeholder="Tất cả"),
        teams=c2.multiselect("Team", teams, key=page.key(f"filter.{code}.team.{'|'.join(teams)}"),
                             format_func=team_text, placeholder="Tất cả"),
        oc_no=c3.text_input("Số OC", key=page.key(f"filter.{code}.oc"), placeholder="Gõ một phần") or "",
        name=c4.text_input(name_label, key=page.key(f"filter.{code}.name"), placeholder="Gõ một phần") or "",
    )  # fmt: skip
    left = feature.filter_approvals(FilterApprovalsRequest(rows=rows, wanted=wanted)).rows
    # ticks are kept by row position: without a new key, those of approved rows would land on the rows that remain
    shown = (wanted, tuple(r.costsheet_id for r in left))
    before, rev = page.state.get(f"filter.{code}.last", (shown, 0))
    if before != shown:
        rev += 1
    page.state.set(f"filter.{code}.last", (shown, rev))
    return left, page.key(f"grid.{code}.{rev}")


def average_tiles(feature: WovenCostingController, chosen: list[TaskRowDTO], *, jobs: bool) -> None:
    """BR-219: averages of the ticked rows, USD per metre."""
    if not chosen:
        return
    found = feature.average_approvals(AverageApprovalsRequest(rows=chosen))
    a = found.average

    def money(value: Any) -> str:
        return format_number(value, 4) if a.meters else "-"

    def percent(value: Any) -> str:
        return pct_text(value) if a.meters else "-"

    first = [("Số phiếu", format_number(a.count)), ("Tổng số mét", format_number(a.meters)), ("GP%", percent(a.gp_pct))]
    if jobs:
        stat_row([*first, ("Avg doanh thu (USD/m)", money(a.sell)), ("Avg GP (USD/m)", money(a.gp))])
    else:  # two rows: eight tiles in one row cut the numbers
        stat_row([*first, ("OP%", percent(a.op_pct))])
        stat_row([("Avg FOB (USD/m)", money(a.sell)), ("Avg COGS (USD/m)", money(a.cogs)),
                  ("Avg GP (USD/m)", money(a.gp)), ("Avg OP (USD/m)", money(a.op))])  # fmt: skip
    if found.left_out_text:
        st.caption(found.left_out_text)


# ---- UC-110 --------------------------------------------------------------------------------------------------------
def costsheet_row(w: CostsheetResponse) -> TaskRowDTO:
    """Screen 2: the open costsheet as a row of the low GP window."""
    r = w.result
    return TaskRowDTO(
        costsheet_id=w.id, costsheet_no=w.costsheet_no, version=w.version, customer_name=w.input.customer_name,
        tcfno=w.input.tcfno, sales_name=w.sales_name, sell_usd=r.sell_price_usd, gp_pct=r.gp_pct,
        gp_threshold=r.gp_threshold, op_pct=r.op_pct, gp_below=r.gp_below,
    )  # fmt: skip


def job_row(w: DyeingJobResponse) -> TaskRowDTO:
    """Screen 8: the open job order as a row of the low GP window."""
    names = dict.fromkeys(line.item_code for line in w.input.lines if line.item_code)
    return TaskRowDTO(
        costsheet_id=w.id, costsheet_no=w.job_no, customer_name=w.input.customer_name, fabric_name=", ".join(names),
        sales_name=w.sales_name, sell_usd=w.revenue_per_m_usd, gp_pct=w.gp_pct, gp_threshold=w.gp_threshold,
        gp_below=w.gp_below,
    )  # fmt: skip


def low_gp_dialog(
    state: SessionState,
    key: str,
    low: Sequence[TaskRowDTO],
    total: int,
    action: Callable[[str | None], ActionResult],
    *,
    jobs: bool,
    notes: Sequence[str] = (),
) -> None:
    """The window that must be confirmed before a document with GP% below its threshold is approved (BR-220)."""

    def table() -> None:
        name = "Tên hàng" if jobs else "Mã vải"
        price = "Doanh thu TB (USD/m)" if jobs else "Giá bán (USD/m)"
        percents = ["GP%", "Ngưỡng GP%"] if jobs else ["GP%", "Ngưỡng GP%", "OP%"]
        rows = [
            {"Số phiếu": f"{r.costsheet_no} v{r.version}" if r.version else r.costsheet_no,
             "Khách hàng": r.customer_name, name: r.fabric_name if jobs else r.tcfno, "Sales": r.sales_name,
             price: r.sell_usd, "GP%": to_pct(r.gp_pct), "Ngưỡng GP%": to_pct(r.gp_threshold), "OP%": to_pct(r.op_pct)}
            for r in low
        ]  # fmt: skip
        config: dict[str, Any] = {p: st.column_config.NumberColumn(p, format="%.2f %%") for p in percents}
        config[price] = st.column_config.NumberColumn(price, format="%.4f")
        data_table(rows, column_config=config,
                   column_order=["Số phiếu", "Khách hàng", name, "Sales", price, *percents])  # fmt: skip

    confirm_dialog(
        state, key, "⚠️ Có phiếu GP dưới ngưỡng", f"{len(low)} trong {total} phiếu có GP dưới ngưỡng.",
        "Xác nhận duyệt", action, reason_label="Lý do (không bắt buộc)", notes=notes, table=table,
    )  # fmt: skip


def confirmation_line(w: CostsheetResponse | DyeingJobResponse) -> None:
    """BR-221: shown at the top of a document approved below the GP threshold."""
    c = w.gp_confirmation
    if c is None:
        return
    who = c.confirmed_by_name or c.confirmed_by
    st.warning(f"Đã xác nhận duyệt GP dưới ngưỡng: {who}, {format_datetime(c.confirmed_at)}, GP% {pct_text(c.gp_pct)} "
               f"(ngưỡng {pct_text(c.gp_threshold)}).", icon="⚠️")  # fmt: skip
    if c.reason:
        st.caption(f"Lý do: {c.reason}")
