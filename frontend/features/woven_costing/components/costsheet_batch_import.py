"""2026-12-10 (UC-103, UC-104, BR-183..BR-187, F-21): Screen 1, box "Tải costsheet từ Excel" with 2..30 files: the
check table (one row per file), the detail of one file, "Tạo các phiếu nháp" and the result table."""

from datetime import date
from typing import Any

from backend.core.base import UploadedFileDTO
from backend.features.woven_costing import WovenCostingController
from backend.features.woven_costing.dto.common_dto import PriceType, RoleCode, SaleForm
from backend.features.woven_costing.dto.costsheet_import_dto import (
    BatchFileStatus,
    CostsheetBatchCheckResponse,
    CostsheetBatchCreateRequest,
    CostsheetBatchCreateResponse,
    CostsheetBatchExportRequest,
    CostsheetBatchItemDTO,
    CostsheetBatchRowDTO,
    CostsheetFileRequest,
    CostsheetFilesRequest,
    HeaderChoiceDTO,
)
from frontend.core.base_page import BasePage
from frontend.features.woven_costing.components.adjust_box import adjust_table, header_choice, name_pairs_box
from frontend.features.woven_costing.components.customer_dialog import add_customer_dialog
from frontend.features.woven_costing.components.dialogs import confirm_dialog
from frontend.features.woven_costing.components.errors import attempt
from frontend.features.woven_costing.components.excel_import import anomaly_table, compare_table
from frontend.features.woven_costing.components.i18n import (
    data_table,
    download_button,
    editable_table,
    format_number,
    st,
    stat_row,
    tr,
)
from frontend.features.woven_costing.components.labels import enum_values, num, text, to_pct
from frontend.features.woven_costing.components.navigation import open_costsheet
from frontend.features.woven_costing.components.roles import has_any

BATCH = "cs_list.batch"  # (file keys, check response, revision of the table)
BATCH_RESULT = "cs_list.batch_result"  # result of "Tạo các phiếu nháp"
UPLOAD_REV = "cs_list.upload_rev"  # changed after the costsheets are made: the file box is emptied
ICONS = {
    BatchFileStatus.READY: "✅",
    BatchFileStatus.NEED_CUSTOMER: "⚠️",
    BatchFileStatus.NEED_SHEET: "⚠️",
    BatchFileStatus.ERROR: "⛔",
    BatchFileStatus.NEED_HEADER: "⚠️",  # BR-244 (2026-12-30)
    BatchFileStatus.TO_ADJUST: "🟡",
    BatchFileStatus.REFUSED: "⛔",
}
NEED_LABELS = {"market": "Thị trường", "order_type": "Loại đơn hàng", "sale_form": "Hình thức bán",
               "order_meters": "Số lượng (m)"}  # fmt: skip
CHOICES = "cs_list.batch_choices"  # row number -> what sales chose for the file (BR-242, BR-245)
LOCKED = [
    "Dòng", "Tên file", "Trạng thái", "Mã vải", "Số lượng (m)", "Nhà máy", "Giá bán App (VND/m)",
    "Giá bán Excel (VND/m)", "Chênh lệch %", "GP % App", "GP % Excel", "Điểm bất thường", "Ghi chú",
]  # fmt: skip
ORDER = ["Tạo", "Dòng", "Tên file", "Trạng thái", "Khách hàng", "Loại giá", "Mã vải", "Số lượng (m)", "Nhà máy",
         "Giá bán App (VND/m)", "Giá bán Excel (VND/m)", "Chênh lệch %", "GP % App", "GP % Excel",
         "Điểm bất thường", "Ghi chú"]  # fmt: skip  # the 3 columns sales change come first (narrow box)


def file_keys(files: list[UploadedFileDTO]) -> tuple[tuple[str, int], ...]:
    return tuple((f.filename, len(f.content)) for f in files)


def batch_import(page: BasePage, feature: WovenCostingController, options: Any, files: list[UploadedFileDTO]) -> None:
    """UC-103 / UC-104 (BR-183): the box when 2..30 files are chosen, or the result after creating them."""
    state = page.state
    keys = file_keys(files)
    batch = state.get(BATCH)
    if batch is not None and batch[0] != keys:
        state.pop(BATCH)
        batch = None
    if files:
        state.pop(BATCH_RESULT)
        st.caption(f"Đã chọn {format_number(len(files))} file.")
        if st.button("Kiểm tra các file", icon=":material/fact_check:", key=page.key("xb.check")):
            with st.spinner("Đang kiểm tra các file, vui lòng chờ…"):
                checked = attempt(lambda: feature.check_costsheet_files(CostsheetFilesRequest(files=files, as_draft=True)))
            if checked is not None:
                state.set(BATCH, (keys, checked, (batch[2] + 1) if batch else 0))
                state.set(CHOICES, {})
                st.rerun()
    if batch is not None:
        _check_table(page, feature, options, files, batch[1], batch[2])
    result: CostsheetBatchCreateResponse | None = state.get(BATCH_RESULT)
    if result is not None:
        _result_table(page, feature, result)


def _row(r: CostsheetBatchRowDTO) -> dict[str, Any]:
    res, sell, gp = r.result, r.sell, r.gp
    return {
        "Tạo": r.ticked,
        "Dòng": r.row_no,
        "Tên file": res.file_name,
        "Trạng thái": f"{ICONS[r.status]} {tr(r.status.value)}" + _more(r),
        "Mã vải": res.tcfno,
        "Khách hàng": res.customer_name or None,
        "Số lượng (m)": num(res.order_meters),
        "Nhà máy": text(res.template),
        "Loại giá": text(res.price_type) or None,
        "Giá bán App (VND/m)": num(sell.app) if sell else None,
        "Giá bán Excel (VND/m)": num(sell.excel) if sell else None,
        "Chênh lệch %": num(sell.difference_pct) if sell else None,
        "GP % App": to_pct(gp.app) if gp else None,
        "GP % Excel": to_pct(gp.excel) if gp else None,
        "Điểm bất thường": len(res.anomalies),
        "Ghi chú": tr(r.note),
    }


def _more(r: CostsheetBatchRowDTO) -> str:
    if r.error_text:
        return f": {tr(r.error_text)}"
    if r.status == BatchFileStatus.TO_ADJUST:
        return f" ({len(r.result.adjustments)})"
    if r.status == BatchFileStatus.NEED_HEADER:
        return ": " + ", ".join(tr(NEED_LABELS[n]) for n in r.result.needs)
    return ""


def _creatable(row: CostsheetBatchRowDTO, customer: str | None) -> bool:
    """BR-184 / BR-187: ready, or only the customer was missing and sales chose it."""
    return row.status in (BatchFileStatus.READY, BatchFileStatus.TO_ADJUST) or (
        row.status == BatchFileStatus.NEED_CUSTOMER and bool(customer)
    )


def _check_table(page: BasePage, feature: WovenCostingController, options: Any, files: list[UploadedFileDTO],
                 checked: CostsheetBatchCheckResponse, rev: int) -> None:  # fmt: skip
    st.info(checked.message, icon="ℹ️")
    stat_row(
        [
            ("Số file", format_number(len(checked.rows))),
            ("Sẵn sàng", format_number(checked.count(BatchFileStatus.READY))),
            ("Cần điều chỉnh", format_number(checked.count(BatchFileStatus.TO_ADJUST))),
            ("Cần chọn", format_number(checked.count(BatchFileStatus.NEED_CUSTOMER, BatchFileStatus.NEED_SHEET,
                                                     BatchFileStatus.NEED_HEADER))),
            ("Không tạo được", format_number(checked.count(BatchFileStatus.ERROR, BatchFileStatus.REFUSED))),
        ]
    )
    names = [c.name for c in options.customers]
    config = {
        "Tạo": st.column_config.CheckboxColumn("Tạo", width="small"),
        "Dòng": st.column_config.NumberColumn("Dòng", width="small"),
        "Tên file": st.column_config.TextColumn("Tên file", width="medium"),
        "Trạng thái": st.column_config.TextColumn("Trạng thái", width="medium"),
        "Ghi chú": st.column_config.TextColumn("Ghi chú", width="medium"),
        "Khách hàng": st.column_config.SelectboxColumn("Khách hàng", options=names),
        "Loại giá": st.column_config.SelectboxColumn("Loại giá", options=enum_values(PriceType), required=True),
        "Số lượng (m)": st.column_config.NumberColumn("Số lượng (m)", format="localized"),
        "Giá bán App (VND/m)": st.column_config.NumberColumn("Giá bán App (VND/m)", format="localized"),
        "Giá bán Excel (VND/m)": st.column_config.NumberColumn("Giá bán Excel (VND/m)", format="localized"),
        "Chênh lệch %": st.column_config.NumberColumn("Chênh lệch %", format="%.2f %%"),
        "GP % App": st.column_config.NumberColumn("GP % App", format="%.2f %%"),
        "GP % Excel": st.column_config.NumberColumn("GP % Excel", format="%.2f %%"),
    }
    st.caption(
        "Sửa được 3 cột: Tạo, Khách hàng, Loại giá (app điền sẵn theo ô F&I của file: trống / 0 là FOB, lớn hơn 0 là "
        "CIF). Dòng ⛔ hoặc ⚠️ chưa chọn sẽ không được tạo dù có tích. Dòng 🟡 vẫn tạo được phiếu nháp, sửa tiếp trên phiếu."
    )
    edited = editable_table([_row(r) for r in checked.rows], key=page.key(f"xb.table.{rev}"), column_config=config,
                            column_order=ORDER, disabled=LOCKED)  # fmt: skip
    by_no = {int(e["Dòng"]): e for e in edited}
    if st.button("Thêm khách hàng", icon=":material/person_add:", key=page.key("xb.add_customer")):
        add_customer_dialog(page, feature)
    _detail(page, feature, files, checked, rev)
    items, ticked = [], 0
    choices = page.state.get(CHOICES, {})
    for row, file in zip(checked.rows, files, strict=False):
        e = by_no.get(row.row_no, {})
        customer = e.get("Khách hàng") or ""
        create = bool(e.get("Tạo")) and _creatable(row, customer)
        ticked += create
        request = CostsheetFileRequest(
            file=file, price_type=PriceType(e.get("Loại giá") or (row.result.price_type or PriceType.FOB).value),
            sheet_name=row.result.sheet_name, customer_name="" if customer == row.result.customer_name else customer,
            as_draft=True, choice=choices.get(row.row_no, HeaderChoiceDTO()),
        )  # fmt: skip
        reason = tr(row.error_text) or ("" if create else tr(row.status.value))
        items.append(CostsheetBatchItemDTO(row_no=row.row_no, create=create, request=request, reason=reason))
    if st.button("Tạo các phiếu nháp", type="primary", icon=":material/note_add:", disabled=not ticked,
                 key=page.key("xb.create")):  # fmt: skip

        def run(_: str | None) -> tuple[str, tuple[()]]:
            made = feature.create_costsheets_from_files(CostsheetBatchCreateRequest(items=items))
            page.state.pop(BATCH)
            page.state.set(BATCH_RESULT, made)
            page.state.set(UPLOAD_REV, page.state.get(UPLOAD_REV, 0) + 1)  # empty the file box
            return made.message, ()

        confirm_dialog(page.state, page.key("xb.confirm"), "Tạo các phiếu nháp",
                       f"Tạo {ticked} costsheet nháp từ {ticked} file đã tích?", "Tạo phiếu", run)  # fmt: skip


def _detail(page: BasePage, feature: WovenCostingController, files: list[UploadedFileDTO],
            checked: CostsheetBatchCheckResponse, rev: int) -> None:  # fmt: skip
    """The comparison / anomalies / errors of one file; a file with several costing sheets chooses its sheet here."""
    labels = {r.row_no: f"{r.row_no}. {r.result.file_name}" for r in checked.rows}
    picked = st.selectbox("Xem chi tiết file", list(labels), format_func=lambda n: labels[n],
                          key=page.key(f"xb.detail.{rev}"))  # fmt: skip
    row = next((r for r in checked.rows if r.row_no == picked), None)
    if row is None:
        return
    res = row.result
    choices = page.state.get(CHOICES, {})
    sheet, choice = res.sheet_name, choices.get(row.row_no, HeaderChoiceDTO())
    readable = res.template is not None and not res.errors
    if len(res.sheet_options) > 1:
        current = res.sheet_options.index(res.sheet_name) if res.sheet_name in res.sheet_options else 0
        sheet = st.selectbox("Trang tính giá", res.sheet_options, index=current,
                             key=page.key(f"xb.sheet.{rev}.{row.row_no}"))  # fmt: skip
    if readable:  # BR-242, BR-245 (2026-12-30)
        choice = header_choice(res, page.key(f"xb.choice.{rev}.{row.row_no}"), choice)
    again = (len(res.sheet_options) > 1 or readable) and st.button(
        "Kiểm tra lại file này", icon=":material/refresh:", key=page.key(f"xb.recheck.{rev}.{row.row_no}")
    )
    if again:
        file = files[row.row_no - 1]
        one = attempt(lambda: feature.check_costsheet_files(CostsheetFilesRequest(
            files=[file], sheet_names=[sheet or ""], choices=[choice], as_draft=True)))  # fmt: skip
        if one is not None and one.rows:
            fresh = one.rows[0].model_copy(update={"row_no": row.row_no, "note": row.note})
            rows = [fresh if r.row_no == row.row_no else r for r in checked.rows]
            updated = checked.model_copy(update={"rows": rows})
            page.state.set(BATCH, (file_keys(files), updated, rev + 1))
            page.state.set(CHOICES, choices | {row.row_no: choice})
            st.rerun()
    if row.status == BatchFileStatus.NEED_SHEET:
        st.caption('Chọn trang tính giá rồi bấm "Kiểm tra lại file này".')
        return
    if res.errors:
        data_table([{"STT": i, "Lỗi trong file": e} for i, e in enumerate(res.errors, 1)],
                   key=page.key(f"xb.errors.{rev}"))  # fmt: skip
        return
    if res.adjustments:
        st.markdown(f"**Sẽ cần điều chỉnh trên phiếu ({len(res.adjustments)} mục)**")
        adjust_table(res.adjustments, page.key(f"xb.adjust.{rev}"), job=res.sale_form == SaleForm.WEAVING_JOB.value)
    name_pairs_box(page, feature, res, page.key(f"xb.names.{rev}"), is_so=has_any(RoleCode.SO.value))
    if res.needs:
        st.caption('Chọn thông tin còn thiếu ở trên rồi bấm "Kiểm tra lại file này".')
        return
    st.markdown("**So sánh Excel – App**")
    compare_table(res.compare_rows, page.key(f"xb.compare.{rev}"))
    st.markdown("**Điểm bất thường** (phiếu dùng số app tự xác định; tham số lấy theo file)")
    anomaly_table(res.anomalies, page.key(f"xb.anomalies.{rev}"))


def _result_table(page: BasePage, feature: WovenCostingController, result: CostsheetBatchCreateResponse) -> None:
    """BR-187: file -> costsheet number (open it) or the reason; F-21."""
    st.success(result.message, icon="✅")
    data = [
        {
            "id": r.costsheet_id,
            "Dòng": r.row_no,
            "Tên file": r.file_name,
            "Kết quả": "Đã tạo" if r.created else "Không tạo",
            "Số costsheet": r.costsheet_no,
            "Cần điều chỉnh": f"🟡 {r.to_adjust}" if r.to_adjust else "",
            "Lý do": r.reason,
        }
        for r in result.rows
    ]
    picked = data_table(data, selection="single", key=page.key("xb.result"), column_order=[
        "Dòng", "Tên file", "Kết quả", "Số costsheet", "Cần điều chỉnh", "Lý do"])  # fmt: skip
    chosen = picked[0] if picked and picked[0].get("id") else None
    with st.container(horizontal=True, gap="small"):
        open_ = st.button("Mở phiếu đã chọn", icon=":material/folder_open:", disabled=chosen is None,
                          key=page.key("xb.open"))  # fmt: skip
        download_button(
            lambda: feature.export_costsheet_batch(CostsheetBatchExportRequest(rows=result.rows)),
            label="Tải kết quả (Excel)",
            key=page.key("xb.export"),
            file_name=f"ket-qua-tai-costsheet-{date.today():%Y%m%d}.xlsx",
        )
        done = st.button("Đóng kết quả", icon=":material/close:", key=page.key("xb.close"))
    if open_ and chosen is not None:
        open_costsheet(page, str(chosen["id"]))
    if done:
        page.state.pop(BATCH_RESULT)
        st.rerun()
