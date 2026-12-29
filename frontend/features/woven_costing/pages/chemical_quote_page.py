"""Screen 13 - Báo giá hóa chất (phase 2, 2026-12-03, UC-75..UC-81, BR-133..BR-139, BR-146, BR-147): quote lines of
the TCDN plant (Coating with glue layers, Santa, Bonding, Tính năng đặc biệt, Thuốc nhuộm đặc biệt)."""

import hashlib
from typing import Any

from backend.core.gateway import gateway
from backend.features.woven_costing import WovenCostingController
from backend.features.woven_costing.dto.email_dto import SendManualEmailRequest
from backend.features.woven_costing.dto.quote_dto import (
    ChemicalQuoteDTO,
    ChemicalQuoteInputDTO,
    ChemicalQuoteListRequest,
    ChemicalQuoteListResponse,
    ChemicalQuoteRequest,
    ChemicalQuoteResponse,
    DyeBath,
    GetQuoteRequest,
    QuoteFileRequest,
    QuoteKind,
    QuoteLayerDTO,
    QuoteStatus,
    QuoteTarget,
    RecipeLineDTO,
    RepriceRequest,
    ReviewAction,
    ReviewQuotesRequest,
    SalesQuoteRequest,
    SubmitQuotesRequest,
)
from frontend.features.woven_costing.components.dialogs import confirm_dialog
from frontend.features.woven_costing.components.email_dialog import email_dialog
from frontend.features.woven_costing.components.errors import attempt
from frontend.features.woven_costing.components.flash import set_flash, show_flash, with_mail
from frontend.features.woven_costing.components.i18n import (
    data_table,
    download_button,
    editable_table,
    file_upload,
    format_number,
    panel,
    st,
    stat_row,
)
from frontend.features.woven_costing.components.labels import dec, num, req
from frontend.features.woven_costing.components.woven_page import WovenPage

KIND = "cq.kind"
OPEN = "cq.open"  # id of the version open in the editor, "" = new line
EDIT_REV = "cq.rev"  # bumps when another line is opened (fresh widget keys)
LAYERS = "cq.layers"
PREFILL = "quote.prefill"  # set by Screen 15 "Lập báo giá" (request data) or "Sao chép"
DRAFT = "cq.draft"  # the prefill of the new line being typed
FILE_PREVIEW = "cq.file"
REPRICE = "cq.reprice"
ALL = "Tất cả"
INCOMPLETE = "Chưa đủ toa"
ALL_CUSTOMERS = "Tất cả khách hàng"
MONEY = st.column_config.NumberColumn(format="localized")
UNITS = ["%", "g/l"]


def _price(value: Any) -> str:
    return "—" if value is None else format_number(value, 2)


class ChemicalQuotePage(WovenPage):
    title = "Báo giá hóa chất · Chemical quotes"
    icon = "🧴"
    slug = "bao-gia-hoa-chat"
    menu_group = "Báo giá TCDN · TCDN quotes"
    description = "Giá hóa chất Coating, Santa, Bonding, tính năng đặc biệt, thuốc nhuộm đặc biệt của ngành Nhuộm TCDN."

    def render(self) -> None:
        show_flash(self.state)
        feature = gateway.open(WovenCostingController)
        prefill = self.state.get(PREFILL)
        if prefill and prefill.get("target") == QuoteTarget.CHEMICAL.value:  # taken once, kept as the new line's draft
            self.state.pop(PREFILL)
            self.state.set(DRAFT, prefill)
            self.state.set(KIND, prefill.get("kind") or QuoteKind.COATING.value)
            self.state.set(OPEN, "")
            self.state.set(EDIT_REV, int(self.state.get(EDIT_REV, 0)) + 1)
        kinds = [k.value for k in QuoteKind]
        kind = QuoteKind(st.segmented_control("Loại", kinds, default=self.state.get(KIND) or kinds[0], required=True,
                                              key=self.key(f"kind.{self.state.get(EDIT_REV, 0)}")) or kinds[0])  # fmt: skip
        if kind.value != self.state.get(KIND):
            self.state.set(KIND, kind.value)
            self.state.pop(OPEN)
        f1, f2, f3, f4 = st.columns(4)
        text = f1.text_input("Tên SY / mã hàng / mã", key=self.key("text"))
        customer = f2.text_input("Khách hàng", key=self.key("customer"))
        treatment = f3.text_input("Gia công / tính năng", key=self.key("treatment"))
        status = f4.selectbox("Trạng thái", [ALL, *(s.value for s in QuoteStatus)], key=self.key("status"))
        request = ChemicalQuoteListRequest(kind=kind, text=text or "", customer=customer or "",
                                           treatment=treatment or "", status=None if status == ALL else QuoteStatus(status))  # fmt: skip
        data = attempt(lambda: feature.list_chemical_quotes(request))
        if data is None:
            return
        if data.staff:
            counts = data.counts
            stat_row([("Đã duyệt", counts.get(QuoteStatus.APPROVED.value, 0)),
                      ("Chờ duyệt", counts.get(QuoteStatus.WAITING.value, 0)), (INCOMPLETE, counts.get(INCOMPLETE, 0)),
                      ("Nháp", counts.get(QuoteStatus.DRAFT.value, 0))])  # fmt: skip
        picked = self._table(data, kind)
        self._toolbar(feature, data, kind, request, picked)
        if self.state.get(FILE_PREVIEW) is not None or self.state.get("cq.show_file"):
            self._file(feature)
        if self.state.get("cq.show_sales"):
            self._sales_quote(feature, data)
        if self.state.get(REPRICE) is not None:
            self._reprice(feature)
        open_id = self.state.get(OPEN)
        if open_id is None and picked:
            open_id = picked[0]
        if open_id is not None:
            self._editor(feature, data, kind, open_id, self.state.get(DRAFT) if open_id == "" else None)

    # ---- list ------------------------------------------------------------------------------------------------------
    def _table(self, data: ChemicalQuoteListResponse, kind: QuoteKind) -> list[str]:
        rows = []
        for r in data.rows:
            row: dict[str, Any] = {"id": r.id, "Mã": r.quote_code}
            if kind == QuoteKind.DYE:
                row |= {
                    "Mã hàng": r.item_code,
                    "Màu": r.color,
                    "Số bài thuốc": r.recipe_no,
                    "Quy trình": r.standard_process,
                }
            else:
                row |= {"Khách hàng": r.customer_name or ALL_CUSTOMERS, "Tên TC": r.tc_item, "Tên SY": r.sy_item,
                        "Gia công / tính năng": r.treatment, "Quy trình": r.process}  # fmt: skip
            row |= {"Đ/m": num(r.result.price_vnd), "USD/m": num(r.result.price_usd), "Số lớp": len(r.layers),
                    "Ngày cập nhật": f"{r.updated_on:%d/%m/%Y}" if r.updated_on else "",
                    "Trạng thái": INCOMPLETE if r.result.incomplete else r.status.value, "Phiên bản": r.version}  # fmt: skip
            rows.append(row)
        picked = data_table(rows, selection="multi", key=self.key(f"grid.{kind.value}"),
                            column_order=[c for c in (rows[0] if rows else {}) if c != "id"],
                            column_config={"Đ/m": MONEY, "USD/m": st.column_config.NumberColumn(format="%.4f")},
                            empty_message="Chưa có dòng giá.")  # fmt: skip
        return [str(p["id"]) for p in picked]

    def _toolbar(self, feature: WovenCostingController, data: ChemicalQuoteListResponse, kind: QuoteKind,
                 request: ChemicalQuoteListRequest, picked: list[str]) -> None:  # fmt: skip
        with st.container(horizontal=True, gap="small"):
            if data.can_edit and st.button("Thêm dòng giá", type="primary", icon=":material/add:", key=self.key("new")):
                self.state.set(OPEN, "")
                self.state.set(EDIT_REV, int(self.state.get(EDIT_REV, 0)) + 1)
                self.state.pop(DRAFT)
                st.rerun()
            if data.can_import and st.button("Tải từ file", icon=":material/upload_file:", key=self.key("file_btn")):
                self.state.set("cq.show_file", True)
            if data.can_edit and st.button("Tính lại theo giá mới", icon=":material/currency_exchange:",
                                           disabled=not picked, key=self.key("reprice_btn")):  # fmt: skip
                result = attempt(lambda: feature.preview_quote_repricing(RepriceRequest(quote_ids=picked)))
                if result is not None:
                    self.state.set(REPRICE, result)
            if data.can_edit and st.button(
                "Báo giá cho Sales", icon=":material/request_quote:", key=self.key("sales_btn")
            ):
                self.state.set("cq.show_sales", True)
            if data.can_approve and st.button(f"Duyệt các dòng đã chọn ({len(picked)})", icon=":material/done_all:",
                                              disabled=not picked, key=self.key("approve_many")):  # fmt: skip
                confirm_dialog(self.state, self.key("approve_dialog"), "Duyệt báo giá", f"Duyệt {len(picked)} dòng giá đã chọn?",
                               "Duyệt", lambda _: self._review(feature, ReviewAction.APPROVE, picked))  # fmt: skip
            download_button(lambda: feature.export_chemical_quotes(request), label="Xuất Excel", key=self.key("export"),
                            file_name=f"bao-gia-{kind.value}.xlsx")  # fmt: skip

    def _review(self, feature: WovenCostingController, action: ReviewAction, ids: list[str], reason: str = "",
                stamp: str = "") -> tuple[str, list[str]]:  # fmt: skip
        result = feature.review_quotes(ReviewQuotesRequest(target=QuoteTarget.CHEMICAL, action=action, quote_ids=ids,
                                                           reason=reason, data_stamp=stamp))  # fmt: skip
        return with_mail(result, list(result.failed))

    # ---- UC-75 ------------------------------------------------------------------------------------------------------
    def _file(self, feature: WovenCostingController) -> None:
        with panel("Tải báo giá hóa chất từ file", icon="⬆️",
                   description="File [BÁO GIÁ TCDN] - BÁO GIÁ HÓA CHẤT.xlsx: đọc các trang Coating, Santa, Bonding, "
                               "Tinh Nang Dac Biet, Cation&AK; giữ mã CT-…, SA-…, BD-…, DB-…; mã đã có trên app bỏ qua."):  # fmt: skip
            file = file_upload("File báo giá (.xlsx)", types=[".xlsx"], key=self.key("quote_file"))
            preview = self.state.get(FILE_PREVIEW)
            mapping: dict[str, str] = {}
            if preview is not None and preview.unmatched:
                st.warning(f"Còn {len(preview.unmatched)} tên khách hàng chưa ghép được. Chọn khách hàng cho từng tên.",
                           icon="⚠️")  # fmt: skip
                keep = st.checkbox("Giữ nguyên tên như trong file cho các tên không chọn", key=self.key("keep_names"))
                for name in preview.unmatched:
                    chosen = st.selectbox(f'Khách hàng cho "{name}"', ["", ALL_CUSTOMERS, *preview.customers],
                                          key=self.key(f"map.{name}"))  # fmt: skip
                    if chosen:
                        mapping[name] = "" if chosen == ALL_CUSTOMERS else chosen
                    elif keep:
                        mapping[name] = name
            with st.container(horizontal=True, gap="small"):
                check = st.button(
                    "Kiểm tra", icon=":material/fact_check:", disabled=file is None, key=self.key("qf_chk")
                )
                save = st.button("Lưu", type="primary", icon=":material/save:", key=self.key("qf_save"),
                                 disabled=file is None or preview is None)  # fmt: skip
                if st.button("Đóng", key=self.key("qf_close")):
                    self.state.pop(FILE_PREVIEW)
                    self.state.pop("cq.show_file")
                    st.rerun()
            if check and file is not None:
                result = attempt(lambda: feature.preview_quote_file(QuoteFileRequest(file=file, customer_map=mapping)))
                if result is not None:
                    self.state.set(FILE_PREVIEW, result)
                    st.rerun()
            if preview is not None:
                st.info(preview.message, icon="ℹ️")
                for warning in preview.warnings:
                    st.caption(f"⚠️ {warning}")
                if preview.differences:
                    st.markdown(f"**Dòng khác giá file** ({len(preview.differences)})")
                    data_table([{"Mã": d.code, "Loại": d.kind.value, "Tên SY / mã hàng": d.sy_item, "Giá file": num(d.file_price),
                                 "Giá app": num(d.app_price), "Chênh lệch": num(d.difference), "Lý do": d.reason}
                                for d in preview.differences],
                               column_config={c: MONEY for c in ("Giá file", "Giá app", "Chênh lệch")})  # fmt: skip
            if save and file is not None:

                def run(_: str | None) -> tuple[str, tuple[()]]:
                    answer = feature.import_quote_file(QuoteFileRequest(file=file, customer_map=mapping))
                    self.state.pop(FILE_PREVIEW)
                    self.state.pop("cq.show_file")
                    return answer.message, ()

                confirm_dialog(self.state, self.key("qf_dialog"), "Tải báo giá từ file",
                               "Lưu các dòng giá của file (trạng thái Đã duyệt)?", "Lưu", run)  # fmt: skip

    # ---- UC-79 ------------------------------------------------------------------------------------------------------
    def _reprice(self, feature: WovenCostingController) -> None:
        result = self.state.get(REPRICE)
        with panel("Tính lại theo giá mới", icon="💱", description=result.message):
            picked = data_table(
                [{"id": r.id, "Mã": r.code, "Tên": r.label, "Giá đang duyệt": num(r.old_price),
                  "Giá theo bảng mới": num(r.new_price), "Chênh lệch": num(r.difference), "%": num(r.percent)}
                 for r in result.rows],
                selection="multi", key=self.key("reprice_grid"), column_order=["Mã", "Tên", "Giá đang duyệt",
                                                                               "Giá theo bảng mới", "Chênh lệch", "%"],
                column_config={c: MONEY for c in ("Giá đang duyệt", "Giá theo bảng mới", "Chênh lệch")},
                empty_message="Chọn các dòng Đã duyệt trong danh sách rồi bấm lại.",
            )  # fmt: skip
            ids = [str(p["id"]) for p in picked]
            with st.container(horizontal=True, gap="small"):
                if st.button(f"Tạo phiên bản mới chờ duyệt ({len(ids)})", type="primary", disabled=not ids,
                             key=self.key("reprice_go")):  # fmt: skip

                    def run(_: str | None) -> tuple[str, list[str]]:
                        answer = feature.reprice_quotes(RepriceRequest(quote_ids=ids))
                        self.state.pop(REPRICE)
                        return with_mail(answer, list(answer.failed))

                    confirm_dialog(self.state, self.key("reprice_dialog"), "Tính lại theo giá mới",
                                   f"Tạo {len(ids)} phiên bản mới chờ duyệt theo bảng đơn giá mới?", "Tạo", run)  # fmt: skip
                if st.button("Đóng", key=self.key("reprice_close")):
                    self.state.pop(REPRICE)
                    st.rerun()

    # ---- UC-81 ------------------------------------------------------------------------------------------------------
    def _sales_quote(self, feature: WovenCostingController, data: ChemicalQuoteListResponse) -> None:
        with panel("Báo giá cho Sales", icon="🧾", description="Chọn tối đa 10 mã đã duyệt, xem rồi xuất Excel."):
            c1, c2, c3 = st.columns(3)
            order_no = c1.text_input("Số đơn hàng", key=self.key("s_order"))
            customer = c2.text_input("Khách hàng", key=self.key("s_customer"))
            item = c3.text_input("Mã hàng", key=self.key("s_item"))
            c4, c5, c6 = st.columns(3)
            quantity = c4.number_input("Sản lượng", min_value=0.0, value=None, key=self.key("s_qty"))
            unit = c5.selectbox("Đơn vị", ["mét", "yard"], key=self.key("s_unit"))
            process = c6.text_input("Quy trình", key=self.key("s_process"))
            codes = st.text_input("Mã báo giá (cách nhau dấu phẩy, ví dụ CT-390, DB-002)", key=self.key("s_codes"))
            request = SalesQuoteRequest(order_no=order_no or "", customer=customer or "", item_code=item or "",
                                        quantity=dec(quantity), unit=unit, process=process or "",
                                        codes=[c for c in (codes or "").replace(";", ",").split(",") if c.strip()])  # fmt: skip
            with st.container(horizontal=True, gap="small"):
                download_button(lambda: feature.export_sales_quote(request), label="Xuất Excel", key=self.key("s_export"),
                                file_name=f"bao-gia-cho-sales-{order_no or 'moi'}.xlsx")  # fmt: skip
                mail = st.button("Gửi email", icon=":material/mail:", key=self.key("s_mail"),
                                 disabled=not request.codes)  # fmt: skip  # 2026-12-03 email UC-94 (F-18)
                if st.button("Đóng", key=self.key("s_close")):
                    self.state.pop("cq.show_sales")
                    st.rerun()
            if mail:
                email_dialog(self, feature, self.key("s_mail_dialog"), "Báo giá cho Sales",
                             lambda users, addresses, cc, message: SendManualEmailRequest(
                                 kind="F-18", quote=request, usernames=users, addresses=addresses, cc=cc,
                                 message=message))  # fmt: skip

    # ---- UC-76 / UC-77 / UC-78 editor -------------------------------------------------------------------------------
    def _editor(self, feature: WovenCostingController, data: ChemicalQuoteListResponse, kind: QuoteKind, open_id: str,
                prefill: dict[str, Any] | None) -> None:  # fmt: skip
        if open_id:
            view = attempt(lambda: feature.get_chemical_quote(GetQuoteRequest(quote_id=open_id)))
            if view is None:
                return
            base, editable, actions = view.quote, view.editable, [str(a) for a in view.actions]
            for warning in view.warnings:
                st.warning(warning, icon="⚠️")
            if base.kind != kind:  # opened from "Việc chờ tôi": show the tab of its kind
                self.state.set(KIND, base.kind.value)
                self.state.set(EDIT_REV, int(self.state.get(EDIT_REV, 0)) + 1)
                st.rerun()
        else:
            base = ChemicalQuoteDTO(kind=kind, layers=[QuoteLayerDTO()])
            if prefill and prefill.get("fields"):  # "Sao chép": every typed field and the layers
                base = ChemicalQuoteDTO(**prefill["fields"], layers=prefill.get("layers") or [QuoteLayerDTO()])
            elif prefill:
                base = base.model_copy(update={"customer_name": prefill.get("customer", ""), "sy_item": prefill.get("sy", ""),
                                               "tc_item": prefill.get("tcfno", ""), "treatment": prefill.get("treatment", ""),
                                               "process": prefill.get("process", ""), "item_code": prefill.get("tcfno", ""),
                                               "color": prefill.get("color", ""), "request_no": prefill.get("request_no", "")})  # fmt: skip
            view, editable, actions = None, data.can_edit, ["Lưu nháp"]
        rev = f"{open_id or 'new'}.{self.state.get(EDIT_REV, 0)}"
        stamp = self.state.opened_with(self.key(f"e.{rev}.close"), view.data_stamp) if view is not None else ""
        title = f"{base.quote_code} v{base.version} · {base.status.value}" if open_id else "Dòng giá mới"
        with panel(title, icon="✏️" if editable else "📄"):
            if base.request_no:
                st.caption(f"Trả lời yêu cầu báo giá {base.request_no}")
            if base.return_reason:
                st.warning(f"Trưởng ngành trả lại: {base.return_reason}", icon="↩️")
            typed = self._fields(base, kind, data, rev, not editable)
            result = self._calculate(feature, typed, rev) if editable else None
            shown = result.quote if result is not None else base
            self._result(shown, kind)
            self._actions(feature, typed, base, actions, editable, rev, stamp)
            if view is not None and len(view.versions) > 1:
                st.markdown("**Lịch sử phiên bản**")
                data_table([{"Phiên bản": v.version, "Trạng thái": v.status.value, "Đ/m": num(v.result.price_vnd),
                             "Ngày cập nhật": f"{v.updated_on:%d/%m/%Y}" if v.updated_on else "",
                             "Người lập": v.created_by_name, "Người duyệt": v.approved_by_name,
                             "Đang dùng": "✅" if v.in_use else ""} for v in view.versions],
                           column_config={"Đ/m": MONEY})  # fmt: skip

    def _fields(self, base: ChemicalQuoteDTO, kind: QuoteKind, data: ChemicalQuoteListResponse, rev: str,
                off: bool) -> ChemicalQuoteInputDTO:  # fmt: skip
        k = lambda name: self.key(f"e.{rev}.{name}")  # noqa: E731
        values: dict[str, Any] = {"id": base.id, "kind": kind, "request_no": base.request_no}
        if kind == QuoteKind.DYE:
            c1, c2, c3, c4, c5 = st.columns(5)
            values["item_code"] = c1.text_input("Mã hàng", value=base.item_code, key=k("item"), disabled=off)
            values["color"] = c2.text_input("Màu", value=base.color, key=k("color"), disabled=off)
            values["recipe_no"] = c3.text_input("Số bài thuốc", value=base.recipe_no, key=k("recipe"), disabled=off)
            processes = list(dict.fromkeys([*data.standard_processes, base.standard_process] if base.standard_process
                                           else data.standard_processes))  # fmt: skip
            values["standard_process"] = c4.selectbox("Quy trình chuẩn", processes, index=processes.index(base.standard_process)
                                                      if base.standard_process in processes else None,
                                                      key=k("std"), disabled=off) or ""  # fmt: skip
            values["weight_g_m"] = dec(c5.number_input("g/m tính", min_value=0.0, value=num(base.weight_g_m) or 250.0,
                                                       key=k("weight"), disabled=off))  # fmt: skip
        else:
            c1, c2, c3, c4 = st.columns(4)
            customers = ["", *data.customers]
            current = base.customer_name if base.customer_name in customers else ""
            values["customer_name"] = c1.selectbox("Khách hàng (trống = tất cả)", customers, index=customers.index(current),
                                                   key=k("customer"), disabled=off) or ""  # fmt: skip
            values["tc_item"] = c2.text_input("Tên hàng TC", value=base.tc_item, key=k("tc"), disabled=off)
            values["sy_item"] = c3.text_input("Tên hàng SY", value=base.sy_item, key=k("sy"), disabled=off)
            label = "Tính năng" if kind == QuoteKind.FEATURE else "Gia công"
            values["treatment"] = c4.text_input(label, value=base.treatment, key=k("treat"), disabled=off)
            c5, c6, c7, c8 = st.columns(4)
            if kind == QuoteKind.FEATURE:
                # BR-174 (2026-12-09): mandatory for a special feature (4.33)
                values["stage"] = c5.text_input(req("Công đoạn", not off), value=base.stage, key=k("stage"),
                                                disabled=off)  # fmt: skip
                values["manual_price_vnd"] = dec(c6.number_input(req("Đơn giá (đ/m)", not off), min_value=0.0, value=num(base.manual_price_vnd),
                                                                 key=k("manual"), disabled=off))  # fmt: skip
            else:
                values["process"] = c5.text_input("Quy trình", value=base.process, key=k("process"), disabled=off)
                values["speed"] = c6.text_input("Tốc độ (m/phút)", value=base.speed, key=k("speed"), disabled=off)
                if kind == QuoteKind.COATING:
                    values["machine"] = c7.text_input("Máy coating", value=base.machine, key=k("machine"), disabled=off)
                if kind == QuoteKind.BONDING:
                    values["width_inch"] = dec(c7.number_input("Khổ (inch)", min_value=0.0, value=num(base.width_inch) or 60.0,
                                                               key=k("width"), disabled=off))  # fmt: skip
                    values["glue_g_m2"] = dec(c8.number_input("Gam keo / m2", min_value=0.0, value=num(base.glue_g_m2),
                                                              key=k("glue"), disabled=off))  # fmt: skip
                    values["viscosity"] = st.text_input("Độ đặc", value=base.viscosity, key=k("visc"), disabled=off)
                if kind == QuoteKind.SANTA:
                    values["yards_per_100l"] = dec(c7.number_input("Số yard vải cho 100 lít", min_value=0.0,
                                                                   value=num(base.yards_per_100l), key=k("yards"),
                                                                   disabled=off))  # fmt: skip
            values["note"] = st.text_input("Ghi chú", value=base.note, key=k("note"), disabled=off)
        values["layers"] = [] if kind == QuoteKind.FEATURE else self._layers(base, kind, data, rev, off)
        return ChemicalQuoteInputDTO(**values)

    def _layers(self, base: ChemicalQuoteDTO, kind: QuoteKind, data: ChemicalQuoteListResponse, rev: str,
                off: bool) -> list[QuoteLayerDTO]:  # fmt: skip
        names = list(
            dict.fromkeys([*data.chemical_names, *(ln.chemical for layer in base.layers for ln in layer.lines)])
        )
        chem = st.column_config.SelectboxColumn("Hóa chất", options=names, required=True)
        count_key = f"{LAYERS}.{rev}"
        count = int(self.state.get(count_key) or max(len(base.layers), 1))
        if kind != QuoteKind.COATING:
            count = 1
        layers = []
        for i in range(count):
            layer = base.layers[i] if i < len(base.layers) else QuoteLayerDTO()
            glue = layer.glue_gy
            if kind == QuoteKind.COATING:
                st.markdown(f"**Lớp keo {i + 1}**")
                glue = dec(st.number_input("G/Y keo (gam keo / yard)", min_value=0.0, value=num(layer.glue_gy),
                                           key=self.key(f"e.{rev}.glue.{i}"), disabled=off))  # fmt: skip
            if kind == QuoteKind.DYE:
                rows = [{"Công đoạn": ln.bath or DyeBath.HIGH_PRESSURE.value, "Hóa chất": ln.chemical,
                         "Nồng độ": num(ln.amount), "Đơn vị": ln.unit or "%"} for ln in layer.lines]  # fmt: skip
                config = {"Công đoạn": st.column_config.SelectboxColumn(options=[b.value for b in DyeBath], required=True),
                          "Hóa chất": chem, "Nồng độ": st.column_config.NumberColumn(min_value=0, format="%.4f"),
                          "Đơn vị": st.column_config.SelectboxColumn(options=UNITS, required=True)}  # fmt: skip
            else:
                amount = "g/l" if kind == QuoteKind.SANTA else "Số phần"
                rows = [{"Hóa chất": ln.chemical, amount: num(ln.amount)} for ln in layer.lines]
                config = {"Hóa chất": chem, amount: st.column_config.NumberColumn(min_value=0, format="%.4f")}
            if off:
                data_table(rows, column_config=config, empty_message="Chưa có hóa chất.")
                layers.append(layer)
                continue
            edited = editable_table(rows, key=self.key(f"e.{rev}.lines.{i}"), columns=list(config), column_config=config,
                                    allow_add_delete=True)  # fmt: skip
            lines = []
            for r in edited:
                if not r.get("Hóa chất"):
                    continue
                if kind == QuoteKind.DYE:
                    lines.append(RecipeLineDTO(chemical=str(r["Hóa chất"]), amount=dec(r.get("Nồng độ")),
                                               unit=str(r.get("Đơn vị") or "%"), bath=str(r.get("Công đoạn") or "")))  # fmt: skip
                else:
                    lines.append(RecipeLineDTO(chemical=str(r["Hóa chất"]), amount=dec(r.get(list(config)[1]))))
            layers.append(QuoteLayerDTO(glue_gy=glue, lines=lines))
        if kind == QuoteKind.COATING and not off:
            with st.container(horizontal=True, gap="small"):
                if st.button("+ Thêm lớp", key=self.key(f"e.{rev}.add_layer")):
                    self.state.set(count_key, count + 1)
                    st.rerun()
                if count > 1 and st.button("Xóa lớp cuối", key=self.key(f"e.{rev}.del_layer")):
                    self.state.set(count_key, count - 1)
                    st.rerun()
        return layers

    def _calculate(
        self, feature: WovenCostingController, typed: ChemicalQuoteInputDTO, rev: str
    ) -> ChemicalQuoteResponse | None:
        """The price is worked out again whenever a cell changes (not saved)."""
        fingerprint = hashlib.sha256(typed.model_dump_json().encode()).hexdigest()
        cached = self.state.get(f"cq.calc.{rev}")
        if cached is not None and cached[0] == fingerprint:
            return cached[1]
        result = attempt(lambda: feature.calculate_chemical_quote(ChemicalQuoteRequest(quote=typed)))
        if result is not None:
            self.state.set(f"cq.calc.{rev}", (fingerprint, result))
        return result

    def _result(self, quote: ChemicalQuoteDTO, kind: QuoteKind) -> None:
        r = quote.result
        unit = "kg/m" if kind == QuoteKind.DYE else "g/m"
        price = "đ/kg" if kind == QuoteKind.DYE else "đ/g"
        for i, layer in enumerate(r.layers):
            if not layer.lines:
                continue
            if len(r.layers) > 1:
                st.caption(f"Lớp {i + 1}: {_price(layer.total)} đ/m")
            data_table([{"Hóa chất": x.chemical, unit: float(x.quantity), f"Đơn giá ({price})": float(x.unit_price),
                         "Thành tiền (đ/m)": float(x.amount), "Ghi chú": "Chưa có trong bảng đơn giá" if x.missing else ""}
                        for x in layer.lines],
                       column_config={unit: st.column_config.NumberColumn(format="%.6f"), "Thành tiền (đ/m)": MONEY})  # fmt: skip
        if r.extras:
            data_table([{"Cộng thêm": x.chemical, "Thành tiền (đ/m)": float(x.amount)} for x in r.extras],
                       column_config={"Thành tiền (đ/m)": MONEY})  # fmt: skip
        for error in r.errors:
            st.warning(error, icon="⚠️")
        if r.missing_chemicals:
            st.warning(f"Hóa chất chưa có trong bảng đơn giá (đang tính 0): {', '.join(r.missing_chemicals)}", icon="⚠️")
        stat_row([("Giá (đ/m)", INCOMPLETE if r.incomplete else _price(r.price_vnd)),
                  ("USD/m", "—" if r.price_usd is None else format_number(r.price_usd, 4)),
                  ("Bảng đơn giá", r.price_list_code or "—")])  # fmt: skip

    def _actions(self, feature: WovenCostingController, typed: ChemicalQuoteInputDTO, base: ChemicalQuoteDTO,
                 actions: list[str], editable: bool, rev: str, stamp: str) -> None:  # fmt: skip
        with st.container(horizontal=True, gap="small"):
            save = editable and "Lưu nháp" in actions and st.button("Lưu nháp", type="primary", icon=":material/save:",
                                                                     key=self.key(f"e.{rev}.save"))  # fmt: skip
            submit = "Gửi duyệt" in actions and st.button(
                "Gửi duyệt", icon=":material/send:", key=self.key(f"e.{rev}.submit")
            )
            approve = "Duyệt" in actions and st.button(
                "Duyệt", icon=":material/check:", key=self.key(f"e.{rev}.approve")
            )
            give_back = "Trả lại" in actions and st.button(
                "Trả lại", icon=":material/undo:", key=self.key(f"e.{rev}.return")
            )
            stop = "Ngưng dùng" in actions and st.button(
                "Ngưng dùng", icon=":material/block:", key=self.key(f"e.{rev}.stop")
            )
            copy = "Sao chép" in actions and base.id and st.button("Sao chép", icon=":material/content_copy:",
                                                                    key=self.key(f"e.{rev}.copy"))  # fmt: skip
            if st.button("Đóng", key=self.key(f"e.{rev}.close")):
                self.state.set(OPEN, None)
                st.rerun()
        if save:
            saved = attempt(lambda: feature.save_chemical_quote(ChemicalQuoteRequest(quote=typed, data_stamp=stamp)))
            if saved is not None:
                self.state.set(OPEN, saved.quote.id)
                self.state.set(EDIT_REV, int(self.state.get(EDIT_REV, 0)) + 1)
                set_flash(self.state, saved.message, saved.warnings)
                st.rerun()
        if submit and base.id:
            saved = attempt(lambda: feature.save_chemical_quote(ChemicalQuoteRequest(quote=typed, data_stamp=stamp)))
            if saved is not None:
                self.state.forms_saved()
                result = attempt(lambda: feature.submit_quotes(SubmitQuotesRequest(target=QuoteTarget.CHEMICAL,
                                                                                    quote_ids=[saved.quote.id])))  # fmt: skip
                if result is not None:
                    for failed in result.failed:
                        st.error(failed, icon="⛔")
                    if not result.failed:
                        self.state.set(EDIT_REV, int(self.state.get(EDIT_REV, 0)) + 1)
                        set_flash(self.state, *with_mail(result))
                        st.rerun()
        if approve:
            outcome = attempt(lambda: self._review(feature, ReviewAction.APPROVE, [base.id or ""], "", stamp))
            if outcome is not None:
                set_flash(self.state, outcome[0], outcome[1])
                st.rerun()
        if give_back:
            confirm_dialog(self.state, self.key(f"e.{rev}.return_dialog"), "Trả lại báo giá", f"Trả lại {base.quote_code}?",
                           "Trả lại", lambda reason: self._review(feature, ReviewAction.RETURN, [base.id or ""], reason or "", stamp),
                           reason_label="Lý do trả lại")  # fmt: skip
        if stop:
            confirm_dialog(self.state, self.key(f"e.{rev}.stop_dialog"), "Ngưng dùng",
                           f"Ngưng dùng {base.quote_code}? Sales sẽ không chọn được mã này nữa.", "Ngưng dùng",
                           lambda _: self._review(feature, ReviewAction.STOP, [base.id or ""], "", stamp))  # fmt: skip
        if copy:
            self.state.set(PREFILL, {"target": QuoteTarget.CHEMICAL.value, "kind": base.kind.value,
                                     "customer": base.customer_name, "sy": base.sy_item, "tcfno": base.tc_item or base.item_code,
                                     "treatment": base.treatment, "process": base.process, "color": base.color,
                                     "layers": [layer.model_dump() for layer in typed.layers],
                                     "fields": typed.model_dump(exclude={"id", "layers", "request_no"})})  # fmt: skip
            st.rerun()
