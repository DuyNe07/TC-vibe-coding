"""Screen 12 - Đơn giá hóa chất (phase 2, 2026-12-03, UC-72..UC-74, BR-132): SO uploads the chemical price list."""

from datetime import date
from typing import Any

from backend.core.gateway import gateway
from backend.features.woven_costing import WovenCostingController
from backend.features.woven_costing.dto.quote_dto import (
    BlendDTO,
    BlendPartDTO,
    Currency,
    PriceFileRequest,
    PriceListRequest,
    SaveBlendsRequest,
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
    is_english,
    panel,
    st,
    stat_row,
)
from frontend.features.woven_costing.components.labels import dec
from frontend.features.woven_costing.components.woven_page import WovenPage

PICK = "hc.list"
PREVIEW = "hc.preview"
MONEY = st.column_config.NumberColumn(format="localized")


class ChemicalPricePage(WovenPage):
    title = "Đơn giá hóa chất · Chemical price"
    icon = "🧪"
    slug = "don-gia-hoa-chat"
    menu_group = "Phòng SO · SO department"
    description = "Bảng đơn giá hóa chất (đ/kg) dùng cho báo giá của ngành Nhuộm TCDN; SO tải lên theo tháng."

    def render(self) -> None:
        show_flash(self.state)
        feature = gateway.open(WovenCostingController)
        data = attempt(lambda: feature.get_chemical_price_list(PriceListRequest(price_list_id=self.state.get(PICK))))
        if data is None:
            return
        if data.lists:
            labels = {p.id: f"{p.price_list_code} · hiệu lực {p.effective_from:%d/%m/%Y}" for p in data.lists}
            current = data.current.id if data.current else data.lists[0].id
            picked = st.selectbox("Bảng đơn giá", list(labels), index=list(labels).index(current),
                                  format_func=lambda i: labels[i], key=self.key("pick"))  # fmt: skip
            if picked != current:
                self.state.set(PICK, picked)
                st.rerun()
        c = data.current
        if c is not None:
            stat_row([("Số hóa chất", format_number(c.row_count, 0)), ("Dòng USD", format_number(c.usd_count, 0)),
                      ("Hiệu lực từ", f"{c.effective_from:%d/%m/%Y}"), ("Tỷ giá", format_number(c.exchange_rate, 0))])  # fmt: skip
            self._rows(data.rows)
        else:
            empty_state("Chưa có bảng đơn giá hóa chất.", "Phòng SO tải file đơn giá hóa chất ở khung bên dưới.")
        if data.can_edit:
            self._upload(feature, data.default_rate)
        if c is not None:
            self._blends(feature, c.id, data.blends, data.can_edit, data.data_stamp)

    def _rows(self, rows: list[Any]) -> None:
        f1, f2, f3 = st.columns(3)
        name = (f1.text_input("Tên hóa chất", key=self.key("name")) or "").strip().casefold()
        supplier = (f2.text_input("Nhà cung cấp", key=self.key("supplier")) or "").strip().casefold()
        currency = f3.selectbox("Loại tiền", ["Tất cả", *(x.value for x in Currency)], key=self.key("currency"))
        shown = [r for r in rows
                 if (not name or name in f"{r.name} {r.short_name}".casefold())
                 and (not supplier or supplier in r.supplier.casefold())
                 and (currency == "Tất cả" or r.currency.value == currency)]  # fmt: skip
        data_table(
            [{"Tên hóa chất": r.name, "Tên ngắn": r.short_name, "Đơn giá gốc": r.base_price, "Loại tiền": r.currency.value,
              "Đơn giá (đ/kg)": r.price_per_kg, "Đơn vị": r.unit, "Nhà cung cấp": r.supplier, "Tháng": r.month}
             for r in shown],
            column_config={"Đơn giá gốc": MONEY, "Đơn giá (đ/kg)": MONEY}, empty_message="Không có hóa chất phù hợp.",
        )  # fmt: skip

    def _upload(self, feature: WovenCostingController, default_rate: Any) -> None:
        with panel("Tải bảng giá mới", icon="⬆️", description='Dùng file mẫu; cột "Loại tiền" ghi VND hoặc USD (để trống: '
                   "giá dưới 500 hiểu là USD)."):  # fmt: skip
            c1, c2, c3 = st.columns([3, 1, 1])
            with c1:
                file = file_upload("File đơn giá hóa chất (.xlsx)", types=[".xlsx"], key=self.key("file"))
            day = c2.date_input("Ngày hiệu lực", value=date.today().replace(day=1), format="DD/MM/YYYY",
                                key=self.key("day"))  # fmt: skip
            rate = c3.number_input("Tỷ giá (VND/USD)", min_value=0.0, value=float(default_rate or 0) or None,
                                   key=self.key("rate"))  # fmt: skip
            request = PriceFileRequest(file=file, effective_from=day, exchange_rate=dec(rate)) if file else None
            with st.container(horizontal=True, gap="small"):
                download_button(lambda: feature.download_chemical_price_template(PriceListRequest(
                    price_list_id=self.state.get(PICK))), label="Tải file mẫu", key=self.key("tpl"),
                    file_name="don-gia-hoa-chat.xlsx")  # fmt: skip
                check = st.button(
                    "Kiểm tra", icon=":material/fact_check:", disabled=request is None, key=self.key("chk")
                )
                checked = (file.filename if file else None, day, rate)
                stored = self.state.get(PREVIEW)
                preview = stored[1] if stored is not None and stored[0] == checked else None
                save = st.button("Lưu bảng giá", type="primary", icon=":material/save:", key=self.key("save"),
                                 disabled=request is None or preview is None)  # fmt: skip
            if check and request is not None:
                result = attempt(lambda: feature.preview_chemical_prices(request))
                if result is not None:
                    self.state.set(PREVIEW, (checked, result))
                    st.rerun()
            if preview is not None:
                st.info(preview.message, icon="ℹ️")
                for warning in preview.warnings[:20]:
                    st.caption(f"⚠️ {warning}")
                if preview.changes:
                    st.markdown(f"**Hóa chất đổi giá** ({len(preview.changes)}; {preview.affected_quotes} báo giá đã duyệt "
                                "đang dùng các hóa chất này)")  # fmt: skip
                    data_table([{"Hóa chất": x.name, "Giá cũ (đ/kg)": x.old_price, "Giá mới (đ/kg)": x.new_price}
                                for x in preview.changes],
                               column_config={"Giá cũ (đ/kg)": MONEY, "Giá mới (đ/kg)": MONEY})  # fmt: skip
            if save and request is not None:

                def run(_: str | None) -> tuple[str, tuple[()]]:
                    self.state.pop(PREVIEW)
                    return with_mail(feature.save_chemical_prices(request))

                confirm_dialog(self.state, self.key("save_dialog"), "Lưu bảng giá",
                               f"Lưu bảng đơn giá hóa chất hiệu lực từ {day:%d/%m/%Y}?", "Lưu bảng giá", run)  # fmt: skip

    def _blends(self, feature: WovenCostingController, price_list_id: str, blends: list[Any], editable: bool, stamp: str) -> None:  # fmt: skip
        with panel("Hóa chất pha", icon="⚗️", description="Đơn giá = trung bình theo số phần của các thành phần."):
            rows = [{"Tên": b.name, "Thành phần": "; ".join(f"{p.chemical} = {format_number(p.parts)}" for p in b.parts),
                     "Đơn giá (đ/kg)": b.price_per_kg} for b in blends]  # fmt: skip
            if not editable:
                data_table(rows, column_config={"Đơn giá (đ/kg)": MONEY}, empty_message="Chưa có hóa chất pha.")
                return
            st.caption('Thành phần ghi dạng "Tên hóa chất = số phần; …", ví dụ: ET-2000 = 200; Toluene = 1074.')
            form = self.key(f"blends.{price_list_id}")
            stamp = self.state.opened_with(form, stamp)
            edited = editable_table(rows, key=form, columns=["Tên", "Thành phần", "Đơn giá (đ/kg)"],
                                    disabled=["Đơn giá (đ/kg)"], allow_add_delete=True,
                                    column_config={"Đơn giá (đ/kg)": MONEY})  # fmt: skip
            if st.button("Lưu hóa chất pha", icon=":material/save:", key=self.key("save_blends")):
                parsed = [BlendDTO(name=str(r.get("Tên") or ""), parts=self._parts(str(r.get("Thành phần") or "")))
                          for r in edited if r.get("Tên")]  # fmt: skip
                answer = attempt(lambda: feature.save_chemical_blends(SaveBlendsRequest(price_list_id=price_list_id,
                                                                                         blends=parsed, data_stamp=stamp)))  # fmt: skip
                if answer is not None:
                    set_flash(self.state, answer.message)
                    st.rerun()

    @staticmethod
    def _parts(text: str) -> list[BlendPartDTO]:
        """Read back in the viewer's language: 1.074,5 in Vietnamese, 1,074.5 in English (fix 2026-12-24)."""
        thousands, decimal = (",", ".") if is_english() else (".", ",")
        parts = []
        for piece in text.split(";"):
            name, _, amount = piece.partition("=")
            if name.strip():
                number = amount.strip().replace(thousands, "").replace(decimal, ".")
                parts.append(BlendPartDTO(chemical=name.strip(), parts=dec(number)))
        return parts
