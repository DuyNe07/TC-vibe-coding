"""Screen 2 block A "Thông tin đơn" and the create panel (UC-15).

UI change 2026-11-27: main cells shown, the other cells in the folded "Thông tin thêm" (opened by itself when the
costsheet has a low shrinkage without a reason)."""

from datetime import date
from decimal import Decimal
from typing import Any

from backend.features.woven_costing import WovenCostingController
from backend.features.woven_costing.dto.common_dto import (
    CostsheetAction,
    Currency,
    DyePlant,
    Market,
    OrderType,
    PriceType,
    SaleForm,
    ShrinkageException,
)
from backend.features.woven_costing.dto.costsheet_dto import CostsheetResponse, CreateCostsheetRequest
from backend.features.woven_costing.dto.list_dto import CostsheetOptionsResponse
from frontend.core.base_page import BasePage
from frontend.features.woven_costing.components.customer_dialog import add_customer_dialog
from frontend.features.woven_costing.components.errors import attempt
from frontend.features.woven_costing.components.fabric_sources import (
    SOURCE_CHOICES,
    source_line,
    source_notes,
    standard_note,
)
from frontend.features.woven_costing.components.flash import set_flash
from frontend.features.woven_costing.components.i18n import format_number, panel, st
from frontend.features.woven_costing.components.labels import (
    MISSING_KEY,
    dec,
    enum_values,
    index_of,
    mark_missing,
    missing_banner,
    missing_hint,
    missing_names,
    num,
    req,
    required_note,
    reset_missing,
    text,
    with_value,
)
from frontend.features.woven_costing.components.marks import heading
from frontend.features.woven_costing.components.working import CUSTOMER_CHOICE, CUSTOMER_REV, replace_working

DYE_PLANTS = enum_values(DyePlant)
MARKETS = enum_values(Market)
ORDER_TYPES = enum_values(OrderType)
SALE_FORMS = enum_values(SaleForm)
PRICE_TYPES = enum_values(PriceType)
SHRINKAGE_EXCEPTIONS = enum_values(ShrinkageException)
GREIGE = SaleForm.GREIGE.value
DYED = SaleForm.DYED.value
CURRENCIES = enum_values(Currency)
JOB_FORMS = (SaleForm.WEAVING_JOB.value, SaleForm.DYEING_JOB.value)  # 2026-11-25 (BR-89, BR-90)
OUTSOURCE = OrderType.OUTSOURCE.value


def job_order_type(
    sale_form: str | None, old_sale_form: str | None, order_type: str | None, old_type: str | None
) -> str | None:
    """BR-91: switching the sale form to a job form sets Loại đơn = "Gia Công" unless the sales changed it too."""
    if sale_form in JOB_FORMS and sale_form != old_sale_form and order_type == old_type:
        return OUTSOURCE
    return order_type


def _select(label: str, options: list[str], value: Any, key: str, **kwargs: Any) -> str | None:
    current = text(value)
    options = with_value(options, current)
    return st.selectbox(label, options, index=index_of(options, current), key=key, **kwargs)


def customer_box(page: BasePage, feature: WovenCostingController, options: CostsheetOptionsResponse, *,
                 current: str, key: str, can_add: bool, disabled: bool = False,
                 label: str = "Khách hàng") -> str | None:  # fmt: skip
    """Selectbox "Khách hàng" + button "Thêm khách hàng" (UC-18)."""
    chosen = page.state.get(CUSTOMER_CHOICE) or current
    names = [c.name for c in options.customers]
    with st.container(horizontal=True, gap="small", vertical_alignment="bottom"):
        customer = _select(
            label,
            names,
            chosen,
            f"{key}.{page.state.get(CUSTOMER_REV, 0)}",
            placeholder="Chọn khách hàng",
            disabled=disabled,
        )
        if can_add and st.button("Thêm khách hàng", icon=":material/person_add:", key=f"{key}.add", disabled=disabled):
            add_customer_dialog(page, feature)
    if not names:
        st.caption('Chưa có khách hàng. Bấm "Thêm khách hàng" hoặc nhờ SO tải danh sách.')
    return customer


def order_missing(values: dict[str, Any]) -> list[str]:
    """BR-174 (2026-12-09): mandatory cells of Screen 2 left empty (blocks "Gửi duyệt"; listed on "Lưu nháp")."""
    order, price = values.get("order") or {}, values.get("price") or {}
    cells: dict[str, Any] = {
        "Khách hàng": order.get("customer_name"),
        "Mã vải": order.get("tcfno"),
        "Số lượng đặt (m)": order.get("order_meters"),
        "Hình thức bán": order.get("sale_form"),
        "Loại giá": order.get("price_type"),
    }
    if order.get("sale_form") == DYED:
        cells["Giá mộc mua ngoài"] = order.get("greige_buy_input")
    if "price" in values:
        cells["Giá bán"] = price.get("sell_price_input")
    return missing_names(cells)


def greige_box(key: Any, currency: str, value: Any, rate: Any, *, used: bool, off: bool,
               new: bool = False) -> tuple[str, Decimal | None]:  # fmt: skip
    """BR-175 (2026-12-09): "Giá mộc mua ngoài" with VND | USD just above the cell; greyed out when the sale form is
    not Vải Nhuộm; "≈ <số> VND/m" under the cell for a USD price (rate of the costsheet)."""
    currency = st.segmented_control(
        req("Giá mộc mua ngoài", used and not off), CURRENCIES, default=currency or Currency.VND.value, required=True,
        key=key("greige_cur"), disabled=off or not used,
    ) or Currency.VND.value  # fmt: skip
    usd = currency == Currency.USD.value
    amount = st.number_input(
        "Giá mộc mua ngoài (USD/m)" if usd else "Giá mộc mua ngoài (VND/m)", min_value=0.0,
        step=0.01 if usd else 100.0, format="%.4f" if usd else "%.0f", value=num(value),
        key=key("greige_buy"), disabled=off or not used, label_visibility="collapsed",
        placeholder="USD/m" if usd else "VND/m",
    )  # fmt: skip
    if not used:
        st.caption("Chỉ dùng khi Vải Nhuộm.")
    elif usd and amount and rate and not new:
        st.caption(f"≈ {format_number(round(Decimal(str(amount)) * Decimal(str(rate))))} VND/m")
    return currency, dec(amount)


def order_block(
    page: BasePage,
    feature: WovenCostingController,
    w: CostsheetResponse,
    options: CostsheetOptionsResponse,
    sfx: str,
) -> dict[str, Any]:
    """Widgets of block A seeded from the costsheet; returns the header fields of CostsheetInputRequest."""
    data = w.input
    off = not w.editable
    allowed = set(w.allowed_actions)

    def key(name: str) -> str:
        return page.key(f"{name}.{sfx}")

    low = w.result.low_shrinkage
    with panel():
        # UI change 2026-11-27: blue "Nhập liệu" strip; main cells first, the others in "Thông tin thêm"
        heading("Thông tin đơn", editable=not off, icon="📝")
        reset_missing(page.state, w.id)
        if not off:
            required_note()  # BR-174 (2026-12-09)
        c1, c2, c3, c4 = st.columns(4)
        with c1:
            dye_plant = st.segmented_control(
                req("Nhà máy nhuộm", not off),
                DYE_PLANTS,
                default=text(data.dye_plant) or DyePlant.HCM.value,
                required=True,
                key=key("dye_plant"),
                disabled=off,
            )
        with c2:
            customer = customer_box(
                page,
                feature,
                options,
                current=data.customer_name,
                key=key("customer"),
                can_add=CostsheetAction.ADD_CUSTOMER in allowed,
                disabled=off,
                label=req("Khách hàng", not off),
            )
            missing_hint(page.state, "Khách hàng")
        with c3:
            tcfno = st.text_input(req("Mã vải", not off), value=data.tcfno, max_chars=15, key=key("tcfno"),
                                  disabled=off)  # fmt: skip
            missing_hint(page.state, "Mã vải")
            source_line(page, w, key("change_source"))  # 2026-12-30 (BR-231..BR-233)
        with c4:
            meters = st.number_input(req("Số lượng đặt (m)", not off), min_value=0.0, step=100.0,
                                     value=num(data.order_meters), key=key("meters"), disabled=off)  # fmt: skip
            missing_hint(page.state, "Số lượng đặt (m)")
        source_notes(w)
        standard_note(feature, w)  # BR-241 (2026-12-30)
        c1, c2, c3, _ = st.columns(4)
        with c1:
            sale_form = _select(req("Hình thức bán", not off), SALE_FORMS, data.sale_form, key("sale_form"),
                                disabled=off)  # fmt: skip
        with c2:
            price_type = _select(req("Loại giá", not off), PRICE_TYPES, data.price_type, key("price_type"),
                                 disabled=off)  # fmt: skip
        with c3:  # BR-175 (2026-12-09): always shown, VND / USD
            greige_currency, greige_input = greige_box(
                key, text(data.greige_buy_currency) or Currency.VND.value, data.greige_buy_input, w.exchange_rate,
                used=sale_form == DYED, off=off,
            )  # fmt: skip
            missing_hint(page.state, "Giá mộc mua ngoài")
        greige_buy_price = data.greige_buy_price
        if sale_form == DYED and greige_currency == Currency.VND.value:
            greige_buy_price = greige_input
        needs_reason = bool(low and not data.shrinkage_reason)
        more = "Thông tin thêm" + (" · ⚠️ Độ co thấp – cần lý do" if needs_reason else "")
        # UI change 2026-12-07: opened by default (folded, "Số OC" was not seen and "Lưu OC" saved an empty OC); the
        # user may fold it
        with st.expander(more, expanded=True, icon=":material/tune:"):
            c1, c2, c3, c4 = st.columns(4)
            with c1:
                market = _select(req("Thị trường", not off), MARKETS, data.market, key("market"), disabled=off)
            with c2:
                order_type = _select(req("Loại đơn hàng", not off), ORDER_TYPES, data.order_type, key("order_type"),
                                     disabled=off)  # fmt: skip
            style = c3.text_input("Style", value=data.style, max_chars=100, key=key("style"), disabled=off)
            delivery = c4.date_input(
                "Ngày giao hàng", value=data.delivery_date, format="DD/MM/YYYY", key=key("delivery"), disabled=off
            )
            c1, c2, c3, c4 = st.columns(4)
            costing = c1.date_input(
                req("Ngày tính giá", not off),
                value=data.costing_date,
                format="DD/MM/YYYY",
                key=key("costing"),
                disabled=off,
            )
            oc_no = c2.text_input(
                "Số OC",
                value=data.oc_no,
                max_chars=40,
                placeholder="KDV10-SX-LO-0726-6564.1",
                key=key("oc"),
                disabled=not (w.editable or CostsheetAction.SAVE_OC in allowed),
            )
            with c3:
                exception = _select(
                    "Lý do ngoại lệ độ co" + (" :orange-badge[Độ co thấp]" if low else ""),
                    SHRINKAGE_EXCEPTIONS,
                    data.shrinkage_exception,
                    key("shrink_exc"),
                    disabled=off,
                )
            shrinkage_reason = data.shrinkage_reason
            if low or data.shrinkage_reason:
                with c4:
                    shrinkage_reason = st.text_input(
                        req("Lý do độ co thấp / bằng 0", low and not off), value=data.shrinkage_reason, max_chars=300,
                        key=key("shrink_reason"), disabled=off,
                    )  # fmt: skip
                    missing_hint(page.state, "Lý do độ co thấp")
            note = st.text_area("Ghi chú", value=data.note, max_chars=1000, height=68, key=key("note"), disabled=off)
        order_type = job_order_type(sale_form, text(data.sale_form), order_type, text(data.order_type))
    return {
        "dye_plant": dye_plant or text(data.dye_plant),
        "customer_name": customer or "",
        "market": market,
        "order_type": order_type,
        "style": (style or "").strip(),
        "sale_form": sale_form,
        "greige_buy_price": greige_buy_price,
        "greige_buy_currency": greige_currency,
        "greige_buy_input": greige_input if sale_form == DYED else data.greige_buy_input,
        "delivery_date": delivery,
        "costing_date": costing,
        "tcfno": (tcfno or "").strip().upper(),
        "order_meters": dec(meters),
        "price_type": price_type,
        "oc_no": (oc_no or "").strip(),
        "shrinkage_exception": exception or ShrinkageException.NONE.value,
        "shrinkage_reason": (shrinkage_reason or "").strip(),
        "note": (note or "").strip(),
    }


def create_panel(page: BasePage, feature: WovenCostingController, options: CostsheetOptionsResponse) -> None:
    """UC-15 Tạo costsheet: order information -> the app fetches fabric, norms, parameters and calculates."""
    with panel(
        "Tạo costsheet mới",
        icon="➕",
        description="Nhập thông tin đơn, app lấy thông số vải, định mức, tham số và tính ngay.",
    ):
        required_note()  # BR-174 (2026-12-09)
        reset_missing(page.state, "new")
        if page.state.get(MISSING_KEY):
            missing_banner(page.state.get(MISSING_KEY))
        customer = customer_box(page, feature, options, current="", key=page.key("new.customer"), can_add=True,
                                label=req("Khách hàng"))  # fmt: skip
        missing_hint(page.state, "Khách hàng")
        with st.form(page.key("new.form"), border=False):
            c1, c2, c3 = st.columns(3)
            with c1:
                dye_plant = st.segmented_control(
                    req("Nhà máy nhuộm"),
                    DYE_PLANTS,
                    default=DyePlant.HCM.value,
                    required=True,
                    key=page.key("new.dye"),
                )
                market = st.selectbox(req("Thị trường"), MARKETS, index=0, key=page.key("new.market"))
                order_type = st.selectbox(req("Loại đơn hàng"), ORDER_TYPES, index=1,
                                          key=page.key("new.order_type"))  # fmt: skip
                style = st.text_input("Style", max_chars=100, key=page.key("new.style"))
            with c2:
                sale_form = st.selectbox(req("Hình thức bán"), SALE_FORMS, index=1, key=page.key("new.sale_form"))
                # BR-175 (2026-12-09): VND / USD; inside the form the cell is always open (the sale form is read on
                # "Tạo costsheet"), the label says when it is used
                greige_currency, greige_buy = greige_box(
                    lambda n: page.key(f"new.{n}"), Currency.VND.value, None, None, used=True, off=False, new=True
                )
                st.caption("Giá mộc mua ngoài: bắt buộc khi Vải Nhuộm.")
                missing_hint(page.state, "Giá mộc mua ngoài")
                delivery = st.date_input(
                    "Ngày giao hàng", value=None, format="DD/MM/YYYY", key=page.key("new.delivery")
                )
                costing = st.date_input(
                    req("Ngày tính giá"), value=date.today(), format="DD/MM/YYYY", key=page.key("new.costing")
                )
            with c3:
                tcfno = st.text_input(req("Mã vải"), max_chars=15, placeholder="Ví dụ EM35790026",
                                      key=page.key("new.tcfno"))  # fmt: skip
                missing_hint(page.state, "Mã vải")
                fabric_source = st.segmented_control(  # BR-231 (2026-12-30)
                    "Nguồn mã vải", SOURCE_CHOICES, default=SOURCE_CHOICES[0], required=True,
                    key=page.key("new.fabric_source"),
                    help="Mã đã có nguồn chuẩn thì app dùng nguồn chuẩn, ô này chỉ dùng cho mã chưa chốt. Để sẵn WFX; WFX không "
                    "có hoặc thiếu số thì app dùng Peace và ghi rõ trên phiếu.",
                )  # fmt: skip
                meters = st.number_input(
                    req("Số lượng đặt (m)"), min_value=0.0, step=100.0, value=None, key=page.key("new.meters")
                )
                missing_hint(page.state, "Số lượng đặt (m)")
                price_type = st.selectbox(req("Loại giá"), PRICE_TYPES, index=0, key=page.key("new.price_type"))
                oc_no = st.text_input("Số OC (có thể nhập sau)", max_chars=40, key=page.key("new.oc"))
            submitted = st.form_submit_button("Tạo costsheet", type="primary", icon=":material/add:")
        if submitted:
            missing = missing_names({  # BR-174: all empty mandatory cells in one message
                "Khách hàng": customer, "Mã vải": (tcfno or "").strip(), "Số lượng đặt (m)": meters,
                **({"Giá mộc mua ngoài": greige_buy} if sale_form == DYED else {}),
            })  # fmt: skip
            mark_missing(page.state, missing, "new")
            if missing:
                st.rerun()
            created = attempt(
                lambda: feature.create_costsheet(
                    CreateCostsheetRequest(
                        dye_plant=dye_plant or DyePlant.HCM.value,
                        customer_name=customer or "",
                        market=market,
                        order_type=job_order_type(sale_form, SALE_FORMS[1], order_type, ORDER_TYPES[1]),
                        style=(style or "").strip(),
                        sale_form=sale_form,
                        greige_buy_price=greige_buy if greige_currency == Currency.VND.value else None,
                        greige_buy_currency=greige_currency,
                        greige_buy_input=greige_buy,
                        delivery_date=delivery,
                        costing_date=costing,
                        tcfno=(tcfno or "").strip().upper(),
                        order_meters=dec(meters),
                        price_type=price_type,
                        oc_no=(oc_no or "").strip(),
                        fabric_source=fabric_source or SOURCE_CHOICES[0],
                    )
                )
            )
            if created is not None:
                replace_working(page.state, created)
                set_flash(page.state, created.message or f"Đã tạo costsheet {created.costsheet_no}.")
                st.rerun()
