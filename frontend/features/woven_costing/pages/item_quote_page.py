"""Screen 14 - Báo giá từng mặt hàng (phase 2, 2026-12-03, UC-82..UC-84, BR-140, BR-141): the whole dyeing process of
one item / OC priced from the production time of each stage, like the costsheet."""

import hashlib
from datetime import date, timedelta
from typing import Any

from backend.core.gateway import gateway
from backend.features.woven_costing import WovenCostingController
from backend.features.woven_costing.dto.quote_dto import (
    GetQuoteRequest,
    ItemQuoteDTO,
    ItemQuoteInputDTO,
    ItemQuoteListRequest,
    ItemQuoteRequest,
    ItemQuoteResponse,
    ItemStageDTO,
    QuoteStatus,
    QuoteTarget,
    ReviewAction,
    ReviewQuotesRequest,
    StageChemicalDTO,
    SubmitQuotesRequest,
)
from frontend.features.woven_costing.components.dialogs import confirm_dialog
from frontend.features.woven_costing.components.errors import attempt
from frontend.features.woven_costing.components.flash import set_flash, show_flash, with_mail
from frontend.features.woven_costing.components.i18n import (
    data_table,
    download_button,
    editable_table,
    format_number,
    panel,
    st,
    stat_row,
)
from frontend.features.woven_costing.components.labels import dec, from_pct, num, to_pct
from frontend.features.woven_costing.components.woven_page import WovenPage

OPEN = "iq.open"
REV = "iq.rev"
STAGES = "iq.stages"  # (rev, list of stage dicts) being typed
PREFILL = "quote.prefill"
DRAFT = "iq.draft"
ALL = "Tất cả"
MONEY = st.column_config.NumberColumn(format="localized")
SIX = (("Nhân công", "labor"), ("Khấu hao", "depreciation"), ("Điện", "power"), ("Nhiên liệu", "fuel"),
       ("Vật tư", "material"), ("CPQL", "overhead"))  # fmt: skip


class ItemQuotePage(WovenPage):
    title = "Báo giá từng mặt hàng · Item quotes"
    icon = "📑"
    slug = "bao-gia-tung-mat-hang"
    menu_group = "Báo giá TCDN · TCDN quotes"
    description = "Báo giá cả quy trình nhuộm của 1 mã hàng / OC theo thời gian sản xuất từng công đoạn."

    def render(self) -> None:
        show_flash(self.state)
        feature = gateway.open(WovenCostingController)
        prefill = self.state.get(PREFILL)
        if prefill and prefill.get("target") == QuoteTarget.ITEM.value:  # taken once, kept as the new quote's draft
            self.state.pop(PREFILL)
            self.state.set(DRAFT, prefill)
            self.state.set(OPEN, "")
            self.state.set(REV, int(self.state.get(REV, 0)) + 1)
        f1, f2, f3, f4 = st.columns(4)
        text = f1.text_input("Số / mã hàng / OC", key=self.key("text"))
        customer = f2.text_input("Khách hàng", key=self.key("customer"))
        status = f3.selectbox("Trạng thái", [ALL, *(s.value for s in QuoteStatus)], key=self.key("status"))
        today = date.today()
        days = f4.date_input("Ngày tính", value=(today - timedelta(days=365), today), format="DD/MM/YYYY",
                             key=self.key("days"))  # fmt: skip
        start, end = (days[0], days[1]) if isinstance(days, tuple) and len(days) == 2 else (None, None)
        data = attempt(lambda: feature.list_item_quotes(ItemQuoteListRequest(
            text=text or "", customer=customer or "", status=None if status == ALL else QuoteStatus(status),
            date_from=start, date_to=end)))  # fmt: skip
        if data is None:
            return
        rows = [{"id": r.id, "Số": r.item_quote_no, "Phiên bản": r.version, "Mã hàng": r.item_code, "OC": r.oc_no,
                 "Khách hàng": r.customer_name, "Tổng đ/m": num(r.result.total), "USD/m": num(r.result.usd),
                 "Trạng thái": r.status.value, "Người lập": r.created_by_name, "Ngày": f"{r.quote_date:%d/%m/%Y}"
                 if r.quote_date else ""} for r in data.rows]  # fmt: skip
        picked = data_table(rows, selection="single", key=self.key("grid"), column_order=[c for c in (rows[0] if rows else {})
                                                                                          if c != "id"],
                            column_config={"Tổng đ/m": MONEY, "USD/m": st.column_config.NumberColumn(format="%.4f")},
                            empty_message="Chưa có báo giá từng mặt hàng.")  # fmt: skip
        with st.container(horizontal=True, gap="small"):
            if data.can_edit and st.button("Tạo báo giá", type="primary", icon=":material/add:", key=self.key("new")):
                self._open("")
            if picked and st.button("Mở", icon=":material/folder_open:", key=self.key("open")):
                self._open(str(picked[0]["id"]))
        open_id = self.state.get(OPEN)
        if open_id is not None:
            self._editor(feature, open_id, self.state.get(DRAFT) if open_id == "" else None)

    def _open(self, quote_id: str) -> None:
        self.state.pop(DRAFT)
        self.state.set(OPEN, quote_id)
        self.state.set(REV, int(self.state.get(REV, 0)) + 1)
        st.rerun()

    def _editor(self, feature: WovenCostingController, open_id: str, prefill: dict[str, Any] | None) -> None:
        view = attempt(lambda: feature.get_item_quote(GetQuoteRequest(quote_id=open_id)))
        if view is None:
            return
        base = view.quote
        if not open_id and prefill:
            if prefill.get("fields"):
                base = ItemQuoteDTO(**prefill["fields"])
            else:
                base = base.model_copy(update={"item_code": prefill.get("tcfno", ""), "customer_name": prefill.get("customer", ""),
                                               "oc_no": prefill.get("oc_no", ""), "sy_item": prefill.get("sy", ""),
                                               "request_no": prefill.get("request_no", "")})  # fmt: skip
        rev = f"{open_id or 'new'}.{self.state.get(REV, 0)}"
        editable = view.editable
        stamp = self.state.opened_with(self.key(f"a.{rev}.close"), view.data_stamp)
        title = f"{base.item_quote_no} v{base.version} · {base.status.value}" if open_id else "Báo giá mới"
        with panel(title, icon="✏️" if editable else "📄"):
            if base.request_no:
                st.caption(f"Trả lời yêu cầu báo giá {base.request_no}")
            if base.return_reason:
                st.warning(f"Trưởng ngành trả lại: {base.return_reason}", icon="↩️")
            typed = self._header(base, rev, not editable)
            typed = typed.model_copy(update={"stages": self._stages(base, view, rev, not editable)})
            result = self._calculate(feature, typed, rev) if editable else None
            shown = result.quote if result is not None else base
            self._result(shown)
            self._actions(feature, typed, base, [str(a) for a in view.actions], editable, rev, stamp)
            if len(view.versions) > 1:
                st.markdown("**Lịch sử phiên bản**")
                data_table([{"Phiên bản": v.version, "Trạng thái": v.status.value, "Tổng đ/m": num(v.result.total),
                             "Người lập": v.created_by_name, "Người duyệt": v.approved_by_name,
                             "Đang dùng": "✅" if v.in_use else ""} for v in view.versions],
                           column_config={"Tổng đ/m": MONEY})  # fmt: skip

    def _header(self, base: ItemQuoteDTO, rev: str, off: bool) -> ItemQuoteInputDTO:
        k = lambda name: self.key(f"h.{rev}.{name}")  # noqa: E731
        c1, c2, c3, c4 = st.columns(4)
        item = c1.text_input("Mã hàng", value=base.item_code, key=k("item"), disabled=off)
        oc = c2.text_input("Số OC", value=base.oc_no, key=k("oc"), disabled=off)
        customer = c3.text_input("Khách hàng", value=base.customer_name, key=k("customer"), disabled=off)
        sy = c4.text_input("Tên hàng SY", value=base.sy_item, key=k("sy"), disabled=off)
        c5, c6, c7, c8 = st.columns(4)
        day = c5.date_input("Ngày tính", value=base.quote_date or date.today(), format="DD/MM/YYYY", key=k("day"),
                            disabled=off)  # fmt: skip
        greige = c6.number_input("Mật độ ngang mộc", min_value=0.0, value=num(base.weft_density_greige), key=k("greige"),
                                 disabled=off)  # fmt: skip
        finished = c7.number_input("Mật độ ngang TP", min_value=0.0, value=num(base.weft_density_finished),
                                   key=k("finished"), disabled=off)  # fmt: skip
        if greige and finished:
            c8.metric("Độ co", f"{format_number(max(1 - greige / finished, 0) * 100, 2)}%")
        process = st.text_input("Quy trình sản xuất (chữ)", value=base.process_text, max_chars=500, key=k("process"),
                                disabled=off)  # fmt: skip
        return ItemQuoteInputDTO(id=base.id, item_code=item or "", oc_no=oc or "", customer_name=customer or "",
                                 sy_item=sy or "", quote_date=day, weft_density_greige=dec(greige),
                                 weft_density_finished=dec(finished), process_text=process or "",
                                 request_no=base.request_no, note=base.note)  # fmt: skip

    def _stages(self, base: ItemQuoteDTO, view: ItemQuoteResponse, rev: str, off: bool) -> list[ItemStageDTO]:
        """Stage table typed in the cells; choosing one stage shows its chemicals."""
        options = {f"{o.stage} ({o.workshop})": o for o in view.stage_options}
        stages: list[ItemStageDTO] = list(base.stages)  # the rows given to the table never change during the edit
        typed_chem: dict[int, list[dict[str, Any]]] = self.state.get(f"{STAGES}.{rev}") or {}
        rows = [{"Công đoạn": f"{s.stage} ({s.workshop})" if s.stage else None, "Thời gian (phút)": num(s.minutes),
                 "Sản lượng (m)": num(s.output_m), "Tiêu hao (%)": to_pct(s.loss_rate),
                 "Chia co": {True: "Có", False: "Không"}.get(s.divide_shrink, "Tự động") if s.divide_shrink is not None else "Tự động",
                 "Mã giá hóa chất": s.quote_code or None} for s in stages]  # fmt: skip
        config = {
            "Công đoạn": st.column_config.SelectboxColumn(options=list(options), required=True),
            "Thời gian (phút)": st.column_config.NumberColumn(min_value=0, format="%.2f"),
            "Sản lượng (m)": st.column_config.NumberColumn(min_value=0, format="localized"),
            "Tiêu hao (%)": st.column_config.NumberColumn(min_value=0, max_value=99.99, format="%.2f",
                                                          help="Để trống = theo bảng định mức TCDN"),
            "Chia co": st.column_config.SelectboxColumn(options=["Tự động", "Có", "Không"]),
            "Mã giá hóa chất": st.column_config.SelectboxColumn(options=view.quote_codes,
                                                                help="Coating / Santa / Bonding: chọn mã đã duyệt"),
        }  # fmt: skip
        st.markdown("**Công đoạn**")
        if off:
            data_table(rows, column_config=config, empty_message="Chưa có công đoạn.")
            return stages
        edited = editable_table(rows, key=self.key(f"s.{rev}"), columns=list(config), column_config=config,
                                allow_add_delete=True)  # fmt: skip
        new: list[ItemStageDTO] = []
        for i, r in enumerate(edited):
            label = r.get("Công đoạn")
            if not label or label not in options:
                continue
            option = options[label]
            divide = {"Có": True, "Không": False}.get(str(r.get("Chia co") or ""))
            old = stages[i] if i < len(stages) else ItemStageDTO()
            chemicals = old.chemicals if old.stage == option.stage and old.workshop == option.workshop else []
            if i in typed_chem:
                chemicals = [StageChemicalDTO(**c) for c in typed_chem[i]]
            new.append(ItemStageDTO(workshop=option.workshop, stage=option.stage, minutes=dec(r.get("Thời gian (phút)")),
                                    output_m=dec(r.get("Sản lượng (m)")) or dec(1000),
                                    loss_rate=from_pct(r.get("Tiêu hao (%)")), divide_shrink=divide,
                                    quote_code=str(r.get("Mã giá hóa chất") or ""), chemicals=chemicals))  # fmt: skip
        if new:
            labels = [f"{n + 1}. {s.stage} ({s.workshop})" for n, s in enumerate(new)]
            chosen = st.selectbox("Hóa chất của công đoạn", range(len(new)), format_func=lambda n: labels[n],
                                  key=self.key(f"pick.{rev}"))  # fmt: skip
            index = int(chosen or 0)
            stage = new[index]
            if stage.quote_code:
                st.caption(f"Công đoạn dùng giá của mã {stage.quote_code}; bảng hóa chất không tính.")
            first = stages[index] if index < len(stages) else ItemStageDTO()
            given = first.chemicals if (first.stage, first.workshop) == (stage.stage, stage.workshop) else []
            chem_rows = [{"Tên hóa chất": c.chemical, "Nồng độ": c.concentration, "Lượng sử dụng (kg)": num(c.amount)}
                         for c in given]  # fmt: skip
            chem_config = {"Tên hóa chất": st.column_config.SelectboxColumn(options=view.chemical_names, required=True),
                           "Lượng sử dụng (kg)": st.column_config.NumberColumn(min_value=0, format="%.4f")}  # fmt: skip
            edited_chem = editable_table(chem_rows, key=self.key(f"c.{rev}.{index}.{stage.stage}"),
                                         columns=["Tên hóa chất", "Nồng độ", "Lượng sử dụng (kg)"],
                                         column_config=chem_config, allow_add_delete=True)  # fmt: skip
            new[index] = stage.model_copy(update={"chemicals": [
                StageChemicalDTO(chemical=str(c["Tên hóa chất"]), concentration=str(c.get("Nồng độ") or ""),
                                 amount=dec(c.get("Lượng sử dụng (kg)")))
                for c in edited_chem if c.get("Tên hóa chất")]})  # fmt: skip
            typed_chem[index] = [c.model_dump() for c in new[index].chemicals]
            self.state.set(f"{STAGES}.{rev}", typed_chem)
        return new

    def _calculate(
        self, feature: WovenCostingController, typed: ItemQuoteInputDTO, rev: str
    ) -> ItemQuoteResponse | None:
        fingerprint = hashlib.sha256(typed.model_dump_json().encode()).hexdigest()
        cached = self.state.get(f"iq.calc.{rev}")
        if cached is not None and cached[0] == fingerprint:
            return cached[1]
        result = attempt(lambda: feature.calculate_item_quote(ItemQuoteRequest(quote=typed)))
        if result is not None:
            self.state.set(f"iq.calc.{rev}", (fingerprint, result))
        return result

    def _result(self, quote: ItemQuoteDTO) -> None:
        r = quote.result
        if not r.stages:
            return
        rows = []
        for res in r.stages:
            row: dict[str, Any] = {"Công đoạn": res.label, "Tiêu hao (%)": to_pct(res.loss_rate),
                                   "Chia co": "Có" if res.divide_shrink else "Không"}  # fmt: skip
            row |= {label: float(getattr(res.items, field)) for label, field in SIX}
            row |= {"Hóa chất": float(res.items.chemical), "Tổng (đ/m)": float(res.total), "USD": num(res.usd)}
            rows.append(row)
        data_table(rows, column_config={c: MONEY for c in [*(lb for lb, _ in SIX), "Hóa chất", "Tổng (đ/m)"]}
                   | {"USD": st.column_config.NumberColumn(format="%.4f")})  # fmt: skip
        for error in r.errors:
            st.warning(error, icon="⚠️")
        if r.missing_chemicals:
            st.warning(f"Hóa chất chưa có trong bảng đơn giá (đang tính 0): {', '.join(r.missing_chemicals)}", icon="⚠️")
        stat_row([("Độ co", f"{format_number(r.shrinkage * 100, 2)}%"), ("Hóa chất (đ/m)", format_number(r.items.chemical)),
                  ("Tổng (đ/m)", format_number(r.total)), ("USD/m", "—" if r.usd is None else format_number(r.usd, 4))])  # fmt: skip

    def _review(self, feature: WovenCostingController, action: ReviewAction, quote_id: str, stamp: str,
                reason: str = "") -> tuple[str, list[str]]:  # fmt: skip
        result = feature.review_quotes(ReviewQuotesRequest(target=QuoteTarget.ITEM, action=action, quote_ids=[quote_id],
                                                           reason=reason, data_stamp=stamp))  # fmt: skip
        return with_mail(result, list(result.failed))

    def _actions(self, feature: WovenCostingController, typed: ItemQuoteInputDTO, base: ItemQuoteDTO,
                 actions: list[str], editable: bool, rev: str, stamp: str) -> None:  # fmt: skip
        with st.container(horizontal=True, gap="small"):
            save = editable and "Lưu nháp" in actions and st.button("Lưu nháp", type="primary", icon=":material/save:",
                                                                     key=self.key(f"a.{rev}.save"))  # fmt: skip
            submit = "Gửi duyệt" in actions and st.button(
                "Gửi duyệt", icon=":material/send:", key=self.key(f"a.{rev}.submit")
            )
            approve = "Duyệt" in actions and st.button(
                "Duyệt", icon=":material/check:", key=self.key(f"a.{rev}.approve")
            )
            give_back = "Trả lại" in actions and st.button(
                "Trả lại", icon=":material/undo:", key=self.key(f"a.{rev}.return")
            )
            stop = "Ngưng dùng" in actions and st.button(
                "Ngưng dùng", icon=":material/block:", key=self.key(f"a.{rev}.stop")
            )
            copy = "Sao chép" in actions and base.id and st.button("Sao chép", icon=":material/content_copy:",
                                                                    key=self.key(f"a.{rev}.copy"))  # fmt: skip
            if base.id:
                download_button(lambda: feature.export_item_quote(GetQuoteRequest(quote_id=base.id or "")),
                                label="Xuất Excel", key=self.key(f"a.{rev}.export"),
                                file_name=f"{base.item_quote_no}-v{base.version}.xlsx")  # fmt: skip
            if st.button("Đóng", key=self.key(f"a.{rev}.close")):
                self.state.set(OPEN, None)
                st.rerun()
        if save or submit:
            saved = attempt(lambda: feature.save_item_quote(ItemQuoteRequest(quote=typed, data_stamp=stamp)))
            if saved is None:
                return
            self.state.forms_saved()
            if submit:
                result = attempt(lambda: feature.submit_quotes(SubmitQuotesRequest(target=QuoteTarget.ITEM,
                                                                                    quote_ids=[saved.quote.id or ""])))  # fmt: skip
                if result is None:
                    return
                for failed in result.failed:
                    st.error(failed, icon="⛔")
                if result.failed:
                    return
                set_flash(self.state, *with_mail(result))
            else:
                set_flash(self.state, saved.message)
            self.state.set(OPEN, saved.quote.id)
            self.state.set(REV, int(self.state.get(REV, 0)) + 1)
            st.rerun()
        if approve:
            outcome = attempt(lambda: self._review(feature, ReviewAction.APPROVE, base.id or "", stamp))
            if outcome is not None:
                set_flash(self.state, outcome[0], outcome[1])
                st.rerun()
        if give_back:
            confirm_dialog(self.state, self.key(f"a.{rev}.return_dialog"), "Trả lại báo giá",
                           f"Trả lại {base.item_quote_no}?", "Trả lại",
                           lambda reason: self._review(feature, ReviewAction.RETURN, base.id or "", stamp, reason or ""),
                           reason_label="Lý do trả lại")  # fmt: skip
        if stop:
            confirm_dialog(self.state, self.key(f"a.{rev}.stop_dialog"), "Ngưng dùng",
                           f"Ngưng dùng {base.item_quote_no}? Sales sẽ không chọn được báo giá này nữa.", "Ngưng dùng",
                           lambda _: self._review(feature, ReviewAction.STOP, base.id or "", stamp))  # fmt: skip
        if copy:
            self.state.set(PREFILL, {"target": QuoteTarget.ITEM.value,
                                     "fields": typed.model_dump(exclude={"id", "request_no"})})  # fmt: skip
            st.rerun()
