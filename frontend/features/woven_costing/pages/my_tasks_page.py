"""Screen 3 - Việc chờ tôi: costsheets and data waiting for the user (UC-30).

2026-11-27: "Chờ tôi duyệt" shows every column a leader needs, approves many costsheets at once (UC-47) and returns one
from the table (UC-22); "Phiếu gia công chờ tôi duyệt" approves many job orders at once (UC-48)."""

from decimal import Decimal
from typing import Any

from backend.core.base import EmptyRequest
from backend.core.gateway import gateway
from backend.features.woven_costing import WovenCostingController
from backend.features.woven_costing.dto.costsheet_dto import CostsheetActionRequest
from backend.features.woven_costing.dto.list_dto import BulkApproveRequest, TaskGroupDTO, TaskRowDTO
from backend.features.woven_costing.dto.quote_dto import (
    QuoteTarget,
    RequestAction,
    ReviewAction,
    ReviewDocType,
    ReviewQuotesRequest,
    UpdateQuoteRequestRequest,
)
from frontend.features.woven_costing.components.approval_table import (
    NO_MATCH,
    average_tiles,
    filtered_rows,
    low_gp_dialog,
)
from frontend.features.woven_costing.components.dialogs import confirm_dialog
from frontend.features.woven_costing.components.email_settings import my_email_box
from frontend.features.woven_costing.components.flash import show_flash, with_mail
from frontend.features.woven_costing.components.i18n import (
    data_table,
    empty_state,
    format_number,
    panel,
    st,
    stat_row,
    tr,
)
from frontend.features.woven_costing.components.labels import RED_FLAG, team_text, to_pct
from frontend.features.woven_costing.components.navigation import open_costsheet, open_job, prefill_costsheet
from frontend.features.woven_costing.components.numbers import local_dt
from frontend.features.woven_costing.components.standard_source import NAMES_REV, answer_buttons
from frontend.features.woven_costing.components.woven_page import WovenPage
from frontend.features.woven_costing.pages.chemical_quote_page import ChemicalQuotePage
from frontend.features.woven_costing.pages.exchange_rate_page import ExchangeRatePage
from frontend.features.woven_costing.pages.fabric_data_page import FabricDataPage
from frontend.features.woven_costing.pages.item_quote_page import ItemQuotePage
from frontend.features.woven_costing.pages.quote_request_page import QuoteRequestPage

OPEN_REQUESTS = ("Mới", "Đang báo giá", "Chờ duyệt")

ICONS = {
    "approve": "📝",
    "returned": "↩️",
    "no_oc": "🏷️",
    "expired_prices": "⏰",
    "exchange_rate": "💱",
    "missing_yarn": "🧶",
    "yarn_names": "🔗",
    "job_approve": "🎨",
    "job_returned": "↩️",
    "dept_requests": "🔎",
    "quote_approve": "🧴",
    "quote_requests": "📬",
    "quote_returned": "↩️",
    "my_quote_requests": "📬",
}


class MyTasksPage(WovenPage):
    title = "Việc chờ tôi · My tasks"
    icon = "📥"
    slug = "viec-cho-toi"
    menu_group = "Sales"
    description = "Những costsheet và dữ liệu đang chờ bạn xử lý."

    def render(self) -> None:
        show_flash(self.state)
        feature = gateway.open(WovenCostingController)
        data = feature.list_my_tasks(EmptyRequest())
        if data.groups:
            stat_row([(g.title, len(g.rows)) for g in data.groups])
        groups = [g for g in data.groups if g.rows]
        if not groups:
            empty_state("Không có việc nào đang chờ bạn.")
        self._groups(feature, groups)
        my_email_box(self, feature)  # 2026-12-03 email (UC-91)

    def _groups(self, feature: WovenCostingController, groups: list[TaskGroupDTO]) -> None:
        for group in groups:
            with panel(f"{group.title} ({len(group.rows)})", icon=ICONS.get(group.code, "📌")):
                if group.kind == "exchange_rate":
                    for row in group.rows:
                        st.warning(row.reason or group.title, icon="⚠️")
                    self.link_to(ExchangeRatePage, label="Đi tới Tỷ giá")
                elif group.code == "approve":
                    self._approve_costsheets(feature, group)
                elif group.code == "job_approve":
                    self._approve_jobs(feature, group)
                elif group.kind == "department":
                    self._department(group)
                elif group.kind == "dyeing_job":
                    self._jobs(group)
                elif group.kind == "fabric":
                    data_table([{"Mã vải": r.tcfno, "Lý do": r.reason or ""} for r in group.rows])
                    self.link_to(FabricDataPage, label="Đi tới Dữ liệu mã vải")
                elif group.kind == "yarn_name":  # UC-116 (2026-12-30)
                    self._yarn_names(feature, group)
                elif group.kind == "quote":  # 2026-12-03 phase 2
                    self._quotes(feature, group)
                elif group.kind == "quote_request":
                    data_table([{"Số": r.request_no, "Loại": r.request_kind, "Phiếu": r.costsheet_no, "Mã vải": r.tcfno,
                                 "Khách hàng": r.customer_name, "Sales": r.sales_name, "Nội dung": r.reason or "",
                                 "Ngày": local_dt(r.submitted_at)} for r in group.rows],
                               column_config={"Ngày": st.column_config.DatetimeColumn(format="DD/MM/YYYY HH:mm")})  # fmt: skip
                    self.link_to(QuoteRequestPage, label="Đi tới Yêu cầu báo giá")
                elif group.kind == "my_quote_request":
                    self._my_requests(feature, group)
                else:
                    self._costsheets(group)

    def _yarn_names(self, feature: WovenCostingController, group: TaskGroupDTO) -> None:
        """UC-116: SO says whether two names are one yarn."""
        picked = data_table(
            [{"id": r.request_id, "Tên trong file": r.item_names[0], "Tên ở mã vải": r.item_names[1], "Mã vải": r.tcfno,
              "File": r.reason or "", "Người gửi": r.sales_name, "Ngày": local_dt(r.submitted_at)} for r in group.rows],
            selection="single", key=self.key(f"yarn_names.{self.state.get(NAMES_REV, 0)}"),
            column_order=["Tên trong file", "Tên ở mã vải", "Mã vải", "File", "Người gửi", "Ngày"],
            column_config={"Ngày": st.column_config.DatetimeColumn("Ngày", format="DD/MM/YYYY HH:mm")},
        )  # fmt: skip
        row = picked[0] if picked else None
        names = f"{row['Tên trong file']} = {row['Tên ở mã vải']}" if row else ""
        with st.container(horizontal=True, gap="small"):
            answer_buttons(self, feature, str(row["id"]) if row else "", names, self.key("yarn_names.answer"))

    def _quotes(self, feature: WovenCostingController, group: TaskGroupDTO) -> None:
        """Phase 2: quotes waiting for the head of the TCDN plant (approve many at once) / returned to the quoter."""
        picked = data_table(
            [{"id": r.quote_id, "_t": r.quote_target, "Loại báo giá": r.quote_target, "Mã / số": r.quote_code,
              "Tên SY / mã hàng": r.tcfno, "Giá (đ/m)": r.quote_price, "Ghi chú": r.reason or ""} for r in group.rows],
            selection="multi", key=self.key(f"quotes.{group.code}"),
            column_order=["Loại báo giá", "Mã / số", "Tên SY / mã hàng", "Giá (đ/m)", "Ghi chú"],
            column_config={"Giá (đ/m)": st.column_config.NumberColumn(format="localized")},
        )  # fmt: skip
        with st.container(horizontal=True, gap="small"):
            open_one = st.button("Mở", icon=":material/folder_open:", disabled=len(picked) != 1,
                                 key=self.key(f"quotes.{group.code}.open"))  # fmt: skip
            approve = group.code == "quote_approve" and st.button(
                f"Duyệt các dòng đã chọn ({len(picked)})", type="primary", icon=":material/done_all:", disabled=not picked,
                key=self.key("quotes.approve"))  # fmt: skip
        if open_one:
            row = picked[0]
            if row["_t"] == QuoteTarget.ITEM.value:
                self.state.set("iq.open", row["id"])
                self.state.set("iq.rev", int(self.state.get("iq.rev", 0)) + 1)
                self.go_to(ItemQuotePage)
            else:
                self.state.set("cq.open", row["id"])
                self.state.set("cq.rev", int(self.state.get("cq.rev", 0)) + 1)
                self.go_to(ChemicalQuotePage)
        if approve:

            def run(_: str | None) -> tuple[str, list[str]]:
                messages, failed = [], []
                for target in QuoteTarget:
                    ids = [str(p["id"]) for p in picked if p["_t"] == target.value]
                    if ids:
                        result = feature.review_quotes(ReviewQuotesRequest(target=target, action=ReviewAction.APPROVE,
                                                                           quote_ids=ids))  # fmt: skip
                        message, notes = with_mail(result, list(result.failed))
                        messages.append(message)
                        failed += notes
                return " ".join(messages), failed

            confirm_dialog(self.state, self.key("quotes.approve_dialog"), "Duyệt báo giá",
                           f"Duyệt {len(picked)} báo giá đã chọn?", "Duyệt", run)  # fmt: skip

    def _my_requests(self, feature: WovenCostingController, group: TaskGroupDTO) -> None:
        """Phase 2 (UC-89): the requests of this sales person and their answer."""
        picked = data_table(
            [{"rid": r.request_id, "doc": r.costsheet_id, "_d": r.doc_type, "Số": r.request_no, "Loại": r.request_kind,
              "Phiếu": r.costsheet_no, "Mã vải": r.tcfno, "Trạng thái": r.request_status, "Mã đã trả lời": r.quote_code,
              "Nội dung / lý do": r.reason or "", "Ngày": local_dt(r.submitted_at)} for r in group.rows],
            selection="single", key=self.key("my_requests"),
            column_order=["Số", "Loại", "Phiếu", "Mã vải", "Trạng thái", "Mã đã trả lời", "Nội dung / lý do", "Ngày"],
            column_config={"Ngày": st.column_config.DatetimeColumn(format="DD/MM/YYYY HH:mm")},
        )  # fmt: skip
        st.caption('"Đã có giá": mở phiếu, bấm "Chọn giá" ở dòng cần giá và chọn mã đã trả lời (phiếu đã gửi duyệt '
                   "thì làm ở phiên bản sau).")  # fmt: skip
        row = picked[0] if picked else None
        with st.container(horizontal=True, gap="small"):
            open_doc = st.button("Mở phiếu", icon=":material/folder_open:", disabled=row is None,
                                 key=self.key("my_requests.open"))  # fmt: skip
            cancel = st.button("Hủy yêu cầu", icon=":material/close:", key=self.key("my_requests.cancel"),
                               disabled=row is None or row["Trạng thái"] not in OPEN_REQUESTS)  # fmt: skip
        if open_doc and row is not None:
            if row["_d"] == ReviewDocType.JOB.value:
                open_job(self, str(row["doc"]))
            else:
                open_costsheet(self, str(row["doc"]))
        if cancel and row is not None:
            confirm_dialog(self.state, self.key("my_requests.cancel_dialog"), "Hủy yêu cầu", f"Hủy yêu cầu {row['Số']}?",
                           "Hủy yêu cầu", lambda _: (feature.update_quote_request(UpdateQuoteRequestRequest(
                               request_id=str(row["rid"]), action=RequestAction.CANCEL)).message, ()))  # fmt: skip

    def _costsheets(self, group: TaskGroupDTO) -> None:
        picked = data_table(
            [
                {
                    "costsheet_id": r.costsheet_id,
                    "Số costsheet": r.costsheet_no,
                    "Phiên bản": r.version,
                    "Khách hàng": r.customer_name,
                    "Mã vải": r.tcfno,
                    "Sales": r.sales_name,
                    "Ngày tính giá": r.costing_date,
                    "GP%": to_pct(r.gp_pct),
                    "OP%": to_pct(r.op_pct),
                    "Lý do": r.reason or "",
                }
                for r in group.rows
            ],
            column_config={
                "Phiên bản": st.column_config.NumberColumn("Phiên bản", format="v%d", width="small"),
                "Ngày tính giá": st.column_config.DateColumn("Ngày tính giá", format="DD/MM/YYYY"),
                "GP%": st.column_config.NumberColumn("GP%", format="%.2f %%"),
                "OP%": st.column_config.NumberColumn("OP%", format="%.2f %%"),
            },
            column_order=[
                "Số costsheet",
                "Phiên bản",
                "Khách hàng",
                "Mã vải",
                "Sales",
                "Ngày tính giá",
                "GP%",
                "OP%",
                "Lý do",
            ],  # fmt: skip
            selection="single",
            key=self.key(f"grid.{group.code}"),
        )
        if st.button("Mở", icon=":material/folder_open:", key=self.key(f"open.{group.code}"), disabled=not picked):
            open_costsheet(self, str(picked[0]["costsheet_id"]))

    def _department(self, group: TaskGroupDTO) -> None:
        """2026-12-02 "Ngành yêu cầu": requests of a dyeing department and approved documents it rejected."""
        rows = group.rows
        picked = data_table(
            [{"_i": n, "Ngành": r.department, "Loại": r.request_kind, "Số OC": r.oc_no,
              "Số phiếu": f"{r.costsheet_no} v{r.version}" if r.version else r.costsheet_no, "Mã hàng": r.tcfno,
              "Khách hàng": r.customer_name, "Lời nhắn / Lý do": r.reason or "", "Ngày": local_dt(r.submitted_at)}
             for n, r in enumerate(rows)],
            column_config={"Ngày": st.column_config.DatetimeColumn("Ngày", format="DD/MM/YYYY HH:mm")},
            column_order=["Ngành", "Loại", "Số OC", "Số phiếu", "Mã hàng", "Khách hàng", "Lời nhắn / Lý do", "Ngày"],
            selection="single",
            key=self.key(f"grid.{group.code}"),
        )  # fmt: skip
        st.caption('Phiếu đã duyệt bị ngành từ chối: mở phiếu và bấm "Tạo phiên bản mới" để sửa.')
        one = rows[int(picked[0]["_i"])] if picked else None
        with st.container(horizontal=True, gap="small"):
            open_ = st.button("Mở", icon=":material/folder_open:", key=self.key("open.dept"),
                              disabled=one is None or not one.costsheet_id)  # fmt: skip
            create = st.button("Tạo costsheet", icon=":material/add:", key=self.key("new.dept"),
                               disabled=one is None or bool(one.costsheet_id))  # fmt: skip
        if open_ and one is not None and one.costsheet_id:
            if one.doc_type == "Phiếu gia công":
                open_job(self, one.costsheet_id)
            else:
                open_costsheet(self, one.costsheet_id)
        if create and one is not None:
            prefill_costsheet(self, one.customer_name or "", one.tcfno or "", one.oc_no or "")

    def _jobs(self, group: TaskGroupDTO) -> None:
        """2026-11-25: dyeing job orders waiting (Screen 8)."""
        picked = data_table(
            [{"id": r.costsheet_id, "Số phiếu": r.costsheet_no, "Khách hàng": r.customer_name, "Sales": r.sales_name,
              "Ngày tính giá": r.costing_date, "%GP": to_pct(r.gp_pct), "Lý do": r.reason or ""} for r in group.rows],
            column_config={"Ngày tính giá": st.column_config.DateColumn("Ngày tính giá", format="DD/MM/YYYY"),
                           "%GP": st.column_config.NumberColumn("%GP", format="%.2f %%")},
            column_order=["Số phiếu", "Khách hàng", "Sales", "Ngày tính giá", "%GP", "Lý do"],
            selection="single",
            key=self.key(f"grid.{group.code}"),
        )  # fmt: skip
        if st.button("Mở", icon=":material/folder_open:", key=self.key(f"open.{group.code}"), disabled=not picked):
            open_job(self, str(picked[0]["id"]))

    # ---- 2026-11-27: approve from the table (UC-47, UC-48, UC-22) ------------------------------------------------
    def _approve_costsheets(self, feature: WovenCostingController, group: TaskGroupDTO) -> None:
        left, grid_key = filtered_rows(self, feature, group.code, group.rows, "Tên vải")  # UC-109 (2026-12-24)
        rows = {r.costsheet_id: r for r in left}
        picked = data_table(
            [_approval_row(r) for r in left],
            column_config=APPROVAL_CONFIG,
            column_order=APPROVAL_COLUMNS,
            selection="multi",
            key=grid_key,
            empty_message=NO_MATCH,
        )
        chosen = [rows[str(p["costsheet_id"])] for p in picked]
        average_tiles(feature, chosen, jobs=False)
        st.caption(
            f"{RED_FLAG} GP% / OP% dưới ngưỡng. Tick nhiều phiếu để duyệt một lần; tick 1 phiếu để trả lại hoặc mở."
        )
        with st.container(horizontal=True, gap="small", vertical_alignment="bottom"):
            approve = st.button(
                f"Duyệt các phiếu đã chọn ({len(chosen)})" if chosen else "Duyệt các phiếu đã chọn",
                type="primary", icon=":material/done_all:", key=self.key("approve_many"), disabled=not chosen,
            )  # fmt: skip
            one = chosen[0] if len(chosen) == 1 else None
            reason = st.text_input("Lý do trả lại", max_chars=500, key=self.key("return_reason"), disabled=one is None)
            give_back = st.button("Trả lại", icon=":material/undo:", key=self.key("return_one"), disabled=one is None)
            if st.button("Mở", icon=":material/folder_open:", key=self.key("open.approve"), disabled=one is None):
                open_costsheet(self, str(one.costsheet_id) if one else "")
        if approve:
            self._confirm_many(
                "costsheets", "Duyệt costsheet", chosen, feature.approve_costsheets,
                [f"{r.costsheet_no} v{r.version}: GP% {_pct(r.gp_pct)}, OP% {_pct(r.op_pct)}" for r in chosen],
            )  # fmt: skip
        if give_back and one is not None:
            if not (reason or "").strip():
                st.error("Vui lòng nhập lý do trả lại.", icon="⛔")
            else:
                label = f"{one.costsheet_no} v{one.version}"
                confirm_dialog(
                    self.state, self.key("return_dialog"), "Trả lại costsheet",
                    f"Trả lại costsheet {label} cho người lập? Lý do: {reason.strip()}", "Trả lại",
                    lambda _: with_mail(feature.return_costsheet(CostsheetActionRequest(
                        costsheet_id=str(one.costsheet_id), reason=reason.strip()))),
                )  # fmt: skip

    def _approve_jobs(self, feature: WovenCostingController, group: TaskGroupDTO) -> None:
        left, grid_key = filtered_rows(self, feature, group.code, group.rows, "Tên hàng")  # UC-109 (2026-12-24)
        rows = {r.costsheet_id: r for r in left}
        picked = data_table(
            [_job_approval_row(r) for r in left],
            column_config=JOB_CONFIG,
            column_order=JOB_COLUMNS,
            selection="multi",
            key=grid_key,
            empty_message=NO_MATCH,
        )
        chosen = [rows[str(p["id"])] for p in picked]
        average_tiles(feature, chosen, jobs=True)
        with st.container(horizontal=True, gap="small"):
            approve = st.button(
                f"Duyệt các phiếu đã chọn ({len(chosen)})" if chosen else "Duyệt các phiếu đã chọn",
                type="primary", icon=":material/done_all:", key=self.key("approve_jobs"), disabled=not chosen,
            )  # fmt: skip
            one = chosen[0] if len(chosen) == 1 else None
            if st.button("Mở", icon=":material/folder_open:", key=self.key("open.job_approve"), disabled=one is None):
                open_job(self, str(one.costsheet_id) if one else "")
        if approve:
            self._confirm_many(
                "jobs", "Duyệt phiếu gia công", chosen, feature.approve_dyeing_jobs,
                [f"{r.costsheet_no}: %GP {_pct(r.gp_pct)}" for r in chosen],
            )  # fmt: skip

    def _confirm_many(self, what: str, title: str, chosen: list[TaskRowDTO], call: Any, lines: list[str]) -> None:
        """Hộp xác nhận: the ticked orders with their margins; those with "Cần chú ý" listed apart (BR-102). With a GP%
        below its threshold: the low GP window instead (BR-220)."""
        low = [r for r in chosen if r.gp_below]
        notes = [
            f"{r.costsheet_no}{f' v{r.version}' if r.version else ''}: {tr(r.attention)}" for r in chosen if r.attention
        ]
        question = f"Duyệt {len(chosen)} phiếu?\n\n" + "\n".join(f"- {line}" for line in lines)
        if notes:
            question += "\n\nCác phiếu cần chú ý (vẫn duyệt được):"

        def action(reason: str | None) -> tuple[str, list[str]]:
            result = call(_request(chosen, low, reason))
            return with_mail(result, list(result.failed))

        if low:
            low_gp_dialog(self.state, self.key(f"approve_low.{what}"), low, len(chosen), action, jobs=what == "jobs",
                          notes=notes)  # fmt: skip
            return
        confirm_dialog(self.state, self.key(f"approve_dialog.{what}"), title, question, "Duyệt", action, notes=notes)


def _request(rows: list[TaskRowDTO], warned: list[TaskRowDTO], reason: str | None) -> BulkApproveRequest:
    return BulkApproveRequest(ids=[str(r.costsheet_id) for r in rows],
                              warned_ids=[str(r.costsheet_id) for r in warned], reason=reason or "")  # fmt: skip


def _pct(value: Decimal | None) -> str:
    return "-" if value is None else f"{format_number(value * 100, 2)}%"


def _flag(value: Decimal | None, below: bool) -> str:
    return f"{RED_FLAG} {_pct(value)}" if below else _pct(value)


def _money(value: Decimal | None, currency: str | None) -> str:
    if value is None:
        return ""
    return f"{format_number(value, 0 if currency == 'VND' else 4)} {currency or ''}/m".strip()


def _approval_row(r: TaskRowDTO) -> dict[str, Any]:
    """Screen 3 "Chờ tôi duyệt" columns (2026-11-27), in the order of the document."""
    before_after = ""
    if r.prev_sell_price is not None:
        before_after = (
            f"{_money(r.prev_sell_price, r.sell_currency).split(' ')[0]} → {_money(r.sell_price, r.sell_currency)}"
        )
    gp_change = f"{_pct(r.prev_gp_pct)} → {_pct(r.gp_pct)}" if r.prev_gp_pct is not None else ""
    return {
        "costsheet_id": r.costsheet_id,
        "Số costsheet": r.costsheet_no,
        "Phiên bản": r.version,
        "Team": team_text(r.team),
        "Sales": r.sales_name,
        "Khách hàng": r.customer_name,
        "Số OC": r.oc_no or "",
        "Mã vải": r.tcfno,
        "Tên vải": r.fabric_name,
        "Thị trường": r.market,
        "Nhà máy nhuộm": r.dye_plant,
        "Hình thức bán": r.sale_form,
        "Loại đơn": r.order_type,
        "Loại giá": r.price_type,
        "Số lượng đặt (m)": r.order_meters,
        "Ngày tính giá": r.costing_date,
        "Ngày gửi duyệt": local_dt(r.submitted_at),
        "Ngày giao hàng": r.delivery_date,
        "Giá bán": _money(r.sell_price, r.sell_currency),
        "Giá vốn (đ/m)": r.cogs_vnd,
        "GP (đ/m)": r.gp_vnd,
        "GP%": _flag(r.gp_pct, r.gp_below),
        "OP%": _flag(r.op_pct, r.op_below),
        "Giá có VAT": r.price_with_vat,
        "Tiền sợi (đ/m)": r.yarn_per_m,
        "Tiền Dệt (đ/m)": r.weaving_per_m,
        "Tiền Nhuộm (đ/m)": r.dyeing_per_m,
        "Độ co (%)": to_pct(r.shrinkage),
        "Giá bán trước → nay": before_after,
        "GP% trước → nay": gp_change,
        "Cần chú ý": r.attention,
        "Ghi chú của Sales": r.note,
    }


def _job_approval_row(r: TaskRowDTO) -> dict[str, Any]:
    return {
        "id": r.costsheet_id,
        "Số phiếu": r.costsheet_no,
        "Khách hàng": r.customer_name,
        "Số hợp đồng": r.contract_no,
        "Số OC": r.oc_no or "",
        "Tên hàng": r.fabric_name or "",
        "Đơn vị gia công": r.dye_plant,
        "Team": team_text(r.team),
        "Sales": r.sales_name,
        "Ngày tính giá": r.costing_date,
        "Tổng số lượng (m)": r.total_quantity,
        "Tổng giá GC (đ)": r.total_revenue,
        "%GP": _flag(r.gp_pct, r.gp_below),
        "Cần chú ý": r.attention,
    }


APPROVAL_COLUMNS = [k for k in _approval_row(TaskRowDTO()) if k != "costsheet_id"]
APPROVAL_CONFIG = {
    "Số costsheet": st.column_config.TextColumn("Số costsheet", pinned=True),
    "Phiên bản": st.column_config.NumberColumn("Phiên bản", format="v%d", width="small"),
    "Số lượng đặt (m)": st.column_config.NumberColumn("Số lượng đặt (m)", format="localized"),
    "Ngày tính giá": st.column_config.DateColumn("Ngày tính giá", format="DD/MM/YYYY"),
    "Ngày gửi duyệt": st.column_config.DatetimeColumn("Ngày gửi duyệt", format="DD/MM/YYYY HH:mm"),
    "Ngày giao hàng": st.column_config.DateColumn("Ngày giao hàng", format="DD/MM/YYYY"),
    **{c: st.column_config.NumberColumn(c, format="localized") for c in (
        "Giá vốn (đ/m)", "GP (đ/m)", "Giá có VAT", "Tiền sợi (đ/m)", "Tiền Dệt (đ/m)", "Tiền Nhuộm (đ/m)")},
    "Độ co (%)": st.column_config.NumberColumn("Độ co (%)", format="%.2f %%"),
    "Cần chú ý": st.column_config.TextColumn("Cần chú ý", width="large"),
}  # fmt: skip
JOB_COLUMNS = [k for k in _job_approval_row(TaskRowDTO()) if k != "id"]
JOB_CONFIG = {
    "Ngày tính giá": st.column_config.DateColumn("Ngày tính giá", format="DD/MM/YYYY"),
    "Tổng số lượng (m)": st.column_config.NumberColumn("Tổng số lượng (m)", format="localized"),
    "Tổng giá GC (đ)": st.column_config.NumberColumn("Tổng giá GC (đ)", format="localized"),
    "Cần chú ý": st.column_config.TextColumn("Cần chú ý", width="large"),
}
