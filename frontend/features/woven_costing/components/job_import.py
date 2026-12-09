"""2026-12-08 (UC-97..UC-99): Screen 8 box "Tải phiếu gia công từ Excel" (NGC file F-20) and the box "So sánh với
file Excel" of a dyeing job order created from a file."""

from collections.abc import Callable, Sequence
from decimal import Decimal

import streamlit as st

from backend.features.woven_costing import WovenCostingController
from backend.features.woven_costing.dto.dyeing_job_import_dto import (
    DyeingJobFileRequest,
    DyeingJobImportRequest,
    DyeingJobImportResponse,
    JobCompareRowDTO,
)
from backend.features.woven_costing.dto.list_dto import CostsheetOptionsResponse
from frontend.core.base_page import BasePage
from frontend.core.components import data_table, file_upload, stat_row
from frontend.core.formatting import format_datetime, format_number
from frontend.features.woven_costing.components.costsheet_order import customer_box
from frontend.features.woven_costing.components.errors import attempt
from frontend.features.woven_costing.components.excel_import import FLAG, anomaly_table
from frontend.features.woven_costing.components.flash import set_flash
from frontend.features.woven_costing.components.numbers import number_text

PREVIEW = "gc.import_preview"  # (file, result of "Kiểm tra file")


def _money(value: Decimal | None) -> str:
    return "" if value is None else number_text(value, 2)


def _pct(value: Decimal | None) -> str:
    return "" if value is None else f"{number_text(value * 100, 2)}%"


def job_compare_table(rows: Sequence[JobCompareRowDTO], key: str) -> None:
    """4.39a: one row per item line; total norm more than 1 % apart is marked (BR-168)."""
    data = [
        {
            "Dòng": r.line_no,
            "Mã hàng": r.item_code,
            "Định mức Excel (đ/m)": _money(r.total_excel),
            "Định mức App (đ/m)": _money(r.total_app),
            "Chênh lệch (App − Excel)": _money(r.difference),
            "Chênh lệch %": "" if r.difference_pct is None else f"{number_text(r.difference_pct, 2)}%",
            "Định mức TP Excel": _money(r.finished_excel),
            "Định mức TP App": _money(r.finished_app),
            "%GP Excel": _pct(r.gp_pct_excel),
            "%GP App": _pct(r.gp_pct_app),
            "Ghi chú": FLAG if r.flagged else ("Excel không có số" if r.total_excel is None else ""),
        }
        for r in rows
    ]
    data_table(data, key=key, empty_message="Không có số để so sánh.")


def _result(page: BasePage, r: DyeingJobImportResponse, chosen: str = "") -> None:
    if r.errors:
        st.error(r.message, icon="⛔")
        data_table([{"STT": i, "Lỗi trong file": e} for i, e in enumerate(r.errors, 1)], key=page.key("gcx.errors"))
        return
    st.info(r.message, icon="ℹ️")
    stat_row([
        ("Khách hàng", chosen or r.customer_name or "(chọn ở trên)"), ("Số hợp đồng", r.contract_no or "-"),
        ("Hình thức gia công", r.job_form or "-"), ("Số dòng", format_number(len(r.lines))),
        ("Điểm bất thường", format_number(len(r.anomalies))),
    ])  # fmt: skip
    lines = [
        {"Dòng": x.line_no, "Mã hàng": x.item_code, "Style": x.style, "Số OC": x.oc_no, "Nguyên liệu": x.dye_material,
         "Cấp màu": x.color_level, "Công đoạn": x.stages, "Tính năng": x.features,
         "Số lượng (m)": _money(x.quantity_m), "Đơn giá GC (đ/m)": _money(x.job_price_vnd),
         "Báo giá riêng": "Có" if x.quoted else ""}
        for x in r.lines
    ]  # fmt: skip
    st.markdown("**Các dòng mã hàng đọc được**")
    data_table(lines, key=page.key("gcx.lines"))
    if r.compare_rows:
        st.markdown("**So sánh Excel – App**")
        job_compare_table(r.compare_rows, page.key("gcx.compare"))
    st.markdown("**Điểm bất thường**")
    anomaly_table(r.anomalies, page.key("gcx.anomalies"))


def job_import_box(
    page: BasePage, feature: WovenCostingController, options: CostsheetOptionsResponse, opened: Callable[[str], None]
) -> None:
    """UC-97 "Kiểm tra file" then UC-98 "Tạo phiếu gia công" (opens the new job order with ``opened``)."""
    preview = page.state.get(PREVIEW)
    with st.expander("⬆️ Tải phiếu gia công từ Excel", expanded=preview is not None):  # no key (fix 2026-12-07)
        st.caption(
            'Chọn file phiếu gia công nhuộm Sales đã điền (mẫu "Forrmat NGC Nhuộm TCDN", sheet Input). App đọc đầu '
            "phiếu và các dòng mã hàng, tính lại giá theo app và so với sheet Output. Phiếu tạo ra ở trạng thái Nháp."
        )
        file = file_upload("File phiếu gia công (.xlsm / .xlsx)", types=[".xlsm", ".xlsx"], key=page.key("gcx.file"))
        key = (file.filename, len(file.content)) if file else None
        if preview is not None and preview[0] != key:
            page.state.pop(PREVIEW)
            preview = None
        result: DyeingJobImportResponse | None = preview[1] if preview is not None else None
        customer = ""
        if result is not None and result.customer_missing and not result.errors:  # BR-161
            if result.file_customer:
                st.caption(f'Khách hàng trong file "{result.file_customer}" chưa có trong danh mục: chọn khách hàng.')
            else:
                st.caption("File chưa ghi khách hàng: chọn khách hàng trước khi tạo phiếu.")
            customer = customer_box(page, feature, options, current="", key=page.key("gcx.customer"),
                                    can_add=True) or ""  # fmt: skip
        ready = result is not None and not result.errors and bool(result.lines)
        ready = ready and bool(customer or result.customer_name)
        with st.container(horizontal=True, gap="small"):
            check = st.button("Kiểm tra file", icon=":material/fact_check:", disabled=file is None,
                              key=page.key("gcx.check"))  # fmt: skip
            create = st.button("Tạo phiếu gia công", type="primary", icon=":material/note_add:", disabled=not ready,
                               key=page.key("gcx.create"))  # fmt: skip
        if file is None:
            return
        request = DyeingJobFileRequest(file=file, customer_name=customer)
        if check:
            checked = attempt(lambda: feature.preview_dyeing_job_import(request))
            if checked is not None:
                page.state.set(PREVIEW, (key, checked))
                st.rerun()
        if create and ready:
            made = attempt(lambda: feature.create_dyeing_job_from_excel(request))
            if made is not None:
                page.state.pop(PREVIEW)
                set_flash(page.state, made.message)
                opened(made.job_id)
        if result is not None:
            _result(page, result, customer)


def job_import_view(page: BasePage, feature: WovenCostingController, job_id: str) -> None:
    """UC-99: nothing for a job order made by hand."""
    view = attempt(lambda: feature.get_dyeing_job_import(DyeingJobImportRequest(job_id=job_id)))
    if view is None or not view.found:
        return
    with st.container(border=True):
        at = format_datetime(view.uploaded_at) if view.uploaded_at else ""
        st.markdown(f"**📥 So sánh với file Excel** · file {view.file_name} · {view.uploaded_by_name} · {at}")
        st.caption(
            f"Hình thức gia công: {view.job_form or '-'} · Tỷ giá trong file: {_money(view.excel_exchange_rate) or '-'}"
            " · Số lúc tạo phiếu từ file (không tính lại khi phiếu sửa sau đó)."
        )
        job_compare_table(view.compare_rows, page.key(f"gcx.view.{job_id}"))
        st.markdown("**Điểm bất thường**")
        anomaly_table(view.anomalies, page.key(f"gcx.view_anomalies.{job_id}"))
