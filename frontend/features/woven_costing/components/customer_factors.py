"""Factors of a customer (4.7a, 2026-12-25): Screen 5 tab "Hệ số theo khách hàng" (UC-111) and the line of Screen 2 that
tells which ones a costsheet uses (BR-224)."""

from datetime import date
from typing import Any

from backend.core.base import EmptyRequest
from backend.core.current_user import get_current_user, set_current_user
from backend.features.woven_costing import WovenCostingController
from backend.features.woven_costing.dto.common_dto import CostItem, FactorStage, SaleForm
from backend.features.woven_costing.dto.customer_factor_dto import (
    AppliedCustomerFactorsDTO,
    CustomerFactorLineDTO,
    CustomerFactorListResponse,
    CustomerFactorTableDTO,
    SaveCustomerFactorsRequest,
)
from frontend.core.base_page import BasePage
from frontend.features.woven_costing.components.errors import attempt
from frontend.features.woven_costing.components.flash import set_flash
from frontend.features.woven_costing.components.i18n import data_table, editable_table, format_number, st, tr
from frontend.features.woven_costing.components.labels import dec, enum_values, num, text, text_or_empty

SALE_FORMS = [SaleForm.WEAVING_JOB.value, SaleForm.GREIGE.value, SaleForm.FINISHED.value]
ENDS = "Tổng canh dưới"
COLUMNS = ["Công đoạn", "Khoản mục", "Hệ số nhân", "Cộng thêm", "Nguyên liệu hồ", ENDS]
ROW_ID = "id"


def _number(value: Any) -> str:
    """1.5 -> "1,5", 20 -> "20" (no useless zero)."""
    amount = dec(value) or dec(0)
    decimals = max(0, -int(amount.normalize().as_tuple().exponent)) if amount is not None else 0
    return format_number(amount, decimals)


def _factor_text(line: CustomerFactorLineDTO) -> str:
    parts = []
    if line.multiplier != 1 or not line.addition:
        parts.append(f"×{_number(line.multiplier)}")
    if line.addition:
        parts.append(f"{'+' if line.addition > 0 else '-'} {_number(abs(line.addition))}")
    return f"{tr(text(line.stage))} – {tr(text(line.cost_item))} {' '.join(parts)}"


def applied_note(applied: AppliedCustomerFactorsDTO | None) -> None:
    """Screen 2, tab Dệt: the customer factors used by this costsheet (nothing when there is none)."""
    if applied is None or not applied.lines:
        return
    items = "; ".join(_factor_text(line) for line in applied.lines)
    st.info(
        f"Đang áp dụng hệ số của khách {applied.customer_name} (hiệu lực từ {applied.effective_from:%d/%m/%Y}): {items}.",
        icon=":material/percent:",
    )


def _line_rows(lines: list[CustomerFactorLineDTO]) -> list[dict[str, Any]]:
    return [
        {
            "Công đoạn": text(line.stage),
            "Khoản mục": text(line.cost_item),
            "Hệ số nhân": num(line.multiplier),
            "Cộng thêm": num(line.addition),
            "Nguyên liệu hồ": ", ".join(line.size_materials),
            "Tổng canh dưới": line.max_ends,
        }
        for line in lines
    ]


def _numbers() -> dict[str, Any]:
    return {
        "Hệ số nhân": st.column_config.NumberColumn("Hệ số nhân", format="%.4g"),
        "Cộng thêm": st.column_config.NumberColumn("Cộng thêm", format="localized", help="đ/đơn vị của công đoạn"),
        "Tổng canh dưới": st.column_config.NumberColumn("Tổng canh dưới", format="localized"),
    }


def customer_factors_tab(page: BasePage, feature: WovenCostingController, is_so: bool) -> None:
    data = feature.list_customer_factors(EmptyRequest())
    picked = data_table(
        [
            {
                ROW_ID: t.id,
                "Khách hàng": t.customer_name,
                "Hình thức bán": ", ".join(tr(text(f)) for f in t.sale_forms),
                "Hiệu lực từ": t.effective_from,
                "Số dòng": len(t.lines),
                "Đang dùng": t.active,
                "Ghi chú": t.note,
            }
            for t in data.rows
        ],
        column_config={
            "Hiệu lực từ": st.column_config.DateColumn("Hiệu lực từ", format="DD/MM/YYYY"),
            "Đang dùng": st.column_config.CheckboxColumn("Đang dùng"),
        },
        column_order=["Khách hàng", "Hình thức bán", "Hiệu lực từ", "Số dòng", "Đang dùng", "Ghi chú"],
        selection="single",
        key=page.key("customer_factor.grid"),
        empty_message="Chưa có hệ số theo khách hàng.",
    )
    chosen = next((t for t in data.rows if picked and t.id == picked[0][ROW_ID]), None)
    if chosen is not None:
        st.markdown(f"**Các hệ số của khách {chosen.customer_name}**")
        rows = [r | {ENDS: format_number(r[ENDS]) if r[ENDS] else ""} for r in _line_rows(chosen.lines)]
        config = _numbers() | {ENDS: st.column_config.TextColumn(ENDS, alignment="right")}
        data_table(rows, column_config=config, column_order=COLUMNS)
    elif data.rows:
        st.caption("Chọn 1 dòng để xem các hệ số của khách.")
    if not is_so:
        return
    with st.container(horizontal=True, gap="small"):
        add = st.button("Thêm", icon=":material/add:", key=page.key("customer_factor.add"))
        edit = st.button("Sửa", icon=":material/edit:", disabled=chosen is None, key=page.key("customer_factor.edit"))
        stop = st.button("Ngừng dùng", icon=":material/block:", disabled=chosen is None or not chosen.active,
                         key=page.key("customer_factor.stop"))  # fmt: skip
    if add:
        _dialog_of(page, feature, data, None)
    if edit and chosen is not None:
        _dialog_of(page, feature, data, chosen)
    if stop and chosen is not None:
        values = chosen.model_dump(exclude={"active", "customer_name"})
        saved = attempt(lambda: feature.save_customer_factors(SaveCustomerFactorsRequest(**values, active=False)))
        if saved is not None:
            set_flash(page.state, saved.message)
            st.rerun()


def _typed_lines(rows: list[dict[str, Any]]) -> list[CustomerFactorLineDTO]:
    """Rows of the table -> lines (rows left completely empty are skipped, an empty factor means 1 / 0)."""
    lines = []
    for row in rows:
        if not row.get("Công đoạn") and not row.get("Khoản mục"):
            continue
        multiplier, ends = dec(row.get("Hệ số nhân")), row.get("Tổng canh dưới")
        materials = text_or_empty(row.get("Nguyên liệu hồ")).split(",")
        lines.append(
            CustomerFactorLineDTO(
                stage=row.get("Công đoạn"),
                cost_item=row.get("Khoản mục"),
                multiplier=dec(1) if multiplier is None else multiplier,
                addition=dec(row.get("Cộng thêm")) or dec(0),
                size_materials=[m.strip() for m in materials if m.strip()],
                max_ends=int(ends) if ends else None,
            )
        )
    return lines


def _dialog_of(
    page: BasePage,
    feature: WovenCostingController,
    data: CustomerFactorListResponse,
    table: CustomerFactorTableDTO | None,
) -> None:
    user = get_current_user()
    names = {c.id: c.name for c in data.customers}
    if table is not None:  # a customer no longer used stays shown on its own table
        names.setdefault(table.customer_id, table.customer_name)
    ids = list(names)
    config = _numbers() | {
        "Công đoạn": st.column_config.SelectboxColumn("Công đoạn", options=enum_values(FactorStage), required=True),
        "Khoản mục": st.column_config.SelectboxColumn("Khoản mục", options=enum_values(CostItem), required=True),
        "Nguyên liệu hồ": st.column_config.TextColumn("Nguyên liệu hồ", width="medium"),
        "Tổng canh dưới": st.column_config.NumberColumn("Tổng canh dưới", min_value=1, step=1, format="localized"),
    }

    @st.dialog("Hệ số theo khách hàng", width="large")
    def _dialog() -> None:
        set_current_user(user)
        key = page.key(f"customer_factor.dialog.{table.id if table else 'new'}")
        c1, c2 = st.columns([2, 1])
        customer = c1.selectbox(
            "Khách hàng", ids, index=ids.index(table.customer_id) if table else None, format_func=lambda i: names[i],
            placeholder="Chọn khách hàng", key=f"{key}.customer",
        )  # fmt: skip
        effective = c2.date_input(
            "Hiệu lực từ", value=table.effective_from if table else date.today(), format="DD/MM/YYYY", key=f"{key}.eff"
        )
        forms = c1.multiselect(
            "Hình thức bán", SALE_FORMS, default=[text(f) for f in table.sale_forms] if table else SALE_FORMS[:1],
            key=f"{key}.forms",
        )  # fmt: skip
        with c2:
            active = st.toggle("Đang dùng", value=table.active if table else True, key=f"{key}.active")
        note = st.text_input("Ghi chú", value=table.note if table else "", max_chars=300, key=f"{key}.note")
        rows = editable_table(
            _line_rows(table.lines if table else []), key=f"{key}.lines", columns=COLUMNS, column_config=config,
            column_order=COLUMNS, allow_add_delete=True,
        )  # fmt: skip
        st.caption(
            "Định mức mới = định mức × Hệ số nhân + Cộng thêm (để trống = 1 và 0). Mắc = Mắc phân băng. "
            "Nguyên liệu hồ và Tổng canh dưới chỉ dùng cho Mắc Hồ, để trống = luôn áp dụng."
        )
        st.caption(f"Nguyên liệu hồ, cách nhau bằng dấu phẩy: {', '.join(data.size_materials)}")
        if st.button("Lưu", type="primary", icon=":material/save:", key=f"{key}.save"):
            saved = attempt(
                lambda: feature.save_customer_factors(
                    SaveCustomerFactorsRequest(
                        id=table.id if table else None,
                        data_stamp=table.data_stamp if table else "",
                        customer_id=customer or "",
                        sale_forms=forms,
                        effective_from=effective,
                        lines=_typed_lines(rows),
                        active=active,
                        note=(note or "").strip(),
                    )
                )
            )
            if saved is not None:
                set_flash(page.state, saved.message)
                st.rerun()

    _dialog()
