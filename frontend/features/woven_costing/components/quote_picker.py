"""Phase 2 (2026-12-03) on Screens 2 / 8 (TCDN): "Chọn giá" from the approved quotes of the TCDN plant (UC-85, UC-86,
BR-142, BR-143, BR-147), "Yêu cầu báo giá" (UC-87, BR-144), the reason asked when Sales types another price and the
notice of a newer approved price (BR-139)."""

from dataclasses import dataclass
from decimal import Decimal
from typing import Any

import streamlit as st

from backend.core.current_user import get_current_user, set_current_user
from backend.features.woven_costing import WovenCostingController
from backend.features.woven_costing.dto.costsheet_dto import QuotePickDTO
from backend.features.woven_costing.dto.quote_dto import (
    CreateQuoteRequestRequest,
    PickQuoteRequest,
    QuoteKind,
    QuoteOptionDTO,
    QuoteOptionsRequest,
    QuoteRequestListRequest,
    QuoteRequestStatus,
    ReviewDocType,
)
from frontend.core.base_page import BasePage
from frontend.core.components import data_table
from frontend.core.formatting import format_number
from frontend.features.woven_costing.components.errors import attempt
from frontend.features.woven_costing.components.flash import set_flash, with_mail
from frontend.features.woven_costing.components.process_reference import FORCE_CALC

ALL_CUSTOMERS = "Tất cả khách hàng"
EXTRA = "Chi phí phát sinh"
STAGE_KINDS = (("coating", QuoteKind.COATING), ("santa", QuoteKind.SANTA), ("bonding", QuoteKind.BONDING))
OPEN = (QuoteRequestStatus.NEW, QuoteRequestStatus.WORKING, QuoteRequestStatus.WAITING)
TOLERANCE = Decimal("0.005")


@dataclass
class QuoteContext:
    feature: WovenCostingController
    doc_type: ReviewDocType
    doc_id: str
    line_no: int | None
    tcfno: str
    customer: str
    quantity: Decimal | None
    sfx: str


def stage_kind(name: str) -> QuoteKind | None:
    text = (name or "").strip().casefold()
    return next((kind for prefix, kind in STAGE_KINDS if text.startswith(prefix)), None)


def _money(value: Any) -> str:
    return format_number(value or 0, 0)


def _pending_key(ctx: QuoteContext) -> str:
    return f"quote.pending.{ctx.doc_id}.{ctx.line_no}"


def _pick_text(pick: QuotePickDTO | dict[str, Any] | None) -> str:
    if pick is None:
        return "chưa chọn giá"
    p = pick if isinstance(pick, QuotePickDTO) else QuotePickDTO.model_validate(pick)
    when = f" · cập nhật {p.updated_on:%d/%m/%Y}" if p.updated_on else ""
    return f"{p.code} · {_money(p.price)} đ/m{when}"


def _changed(price: Any, pick: dict[str, Any] | None) -> bool:
    if not pick:
        return False
    return abs(Decimal(str(price or 0)) - Decimal(str(pick.get("price") or 0))) > TOLERANCE


def _dump(pick: QuotePickDTO | None) -> dict[str, Any] | None:
    return pick.model_dump() if pick is not None else None


# ---- dialogs ---------------------------------------------------------------------------------------------------------
def _choose_dialog(page: BasePage, ctx: QuoteContext, kind: QuoteKind | None, target: str, index: int) -> None:
    """UC-85 / UC-86: filters one after the other, the matching lines, "Dùng giá này"."""
    user = get_current_user()
    title = "Chọn báo giá từng mặt hàng" if kind is None else f"Chọn giá {kind.value}"

    @st.dialog(title, width="large")
    def dialog() -> None:
        set_current_user(user)
        data = attempt(lambda: ctx.feature.list_quote_options(
            QuoteOptionsRequest(kind=kind, tcfno=ctx.tcfno, customer=ctx.customer)))  # fmt: skip
        if data is None:
            return
        options = list(data.options)
        if kind is None or kind == QuoteKind.DYE:
            text = st.text_input("Tìm mã hàng / màu / số báo giá", value=ctx.tcfno[:10], key=f"{ctx.sfx}.q.find")
            low = (text or "").strip().casefold()
            options = [o for o in options if not low or low in f"{o.code} {o.item_code} {o.color} {o.oc_no}".casefold()]
        else:
            options = _cascade(ctx, options, data.suggestions)
        if not options:
            st.warning('Chưa có giá phù hợp. Đóng khung này và bấm "Yêu cầu báo giá" để gửi ngành TCDN.', icon="⚠️")
            return
        rows = [_option_row(o, kind) for o in options]
        picked = data_table(rows, selection="single", key=f"{ctx.sfx}.q.grid", column_order=[c for c in rows[0] if c != "_c"],
                            column_config={"Giá (đ/m)": st.column_config.NumberColumn(format="localized")})  # fmt: skip
        code = picked[0]["_c"] if picked else (options[0].code if len(options) == 1 else "")
        use = st.button(
            "Dùng giá này", type="primary", icon=":material/check:", disabled=not code, key=f"{ctx.sfx}.q.use"
        )
        if use and code:
            sy = next((o.sy_item for o in options if o.code == code), "")
            answer = attempt(lambda: ctx.feature.pick_quote(PickQuoteRequest(code=code, item=kind is None,
                                                                              tcfno=ctx.tcfno, sy_item=sy)))  # fmt: skip
            if answer is not None:
                pending = list(page.state.get(_pending_key(ctx)) or [])
                pending.append({"target": target, "index": index, "pick": answer.pick.model_dump()})
                page.state.set(_pending_key(ctx), pending)
                set_flash(page.state, *with_mail(answer))
                st.rerun()

    dialog()


def _cascade(ctx: QuoteContext, options: list[QuoteOptionDTO], suggestions: list[str]) -> list[QuoteOptionDTO]:
    """BR-142: Tên SY -> Khách hàng -> Gia công / tính năng -> Quy trình."""
    names = list(dict.fromkeys([*(s for s in suggestions if any(o.sy_item == s for o in options)),
                                *sorted({o.sy_item for o in options})]))  # fmt: skip
    c1, c2, c3, c4 = st.columns(4)
    sy = c1.selectbox("Tên hàng SY", names, key=f"{ctx.sfx}.q.sy")
    found = [o for o in options if o.sy_item == sy]
    customers = sorted({o.customer_name or ALL_CUSTOMERS for o in found})
    customer = c2.selectbox("Khách hàng", ["(tất cả)", *customers], key=f"{ctx.sfx}.q.cus")
    if customer != "(tất cả)":
        found = [o for o in found if (o.customer_name or ALL_CUSTOMERS) == customer]
    treatment = c3.selectbox("Gia công / tính năng", ["(tất cả)", *sorted({o.treatment for o in found})],
                             key=f"{ctx.sfx}.q.tr")  # fmt: skip
    if treatment != "(tất cả)":
        found = [o for o in found if o.treatment == treatment]
    process = c4.selectbox("Quy trình", ["(tất cả)", *sorted({o.process for o in found})], key=f"{ctx.sfx}.q.pr")
    if process != "(tất cả)":
        found = [o for o in found if o.process == process]
    return found


def _option_row(o: QuoteOptionDTO, kind: QuoteKind | None) -> dict[str, Any]:
    if kind is None:
        return {"_c": o.code, "Số báo giá": o.code, "Mã hàng": o.item_code, "Số OC": o.oc_no,
                "Khách hàng": o.customer_name, "Giá (đ/m)": o.price,
                "Ngày": f"{o.updated_on:%d/%m/%Y}" if o.updated_on else ""}  # fmt: skip
    if kind == QuoteKind.DYE:
        return {"_c": o.code, "Mã": o.code, "Mã hàng": o.item_code, "Màu": o.color, "Số bài thuốc": o.recipe_no,
                "Quy trình": o.process, "Giá (đ/m)": o.price}  # fmt: skip
    return {"_c": o.code, "Mã": o.code, "Khách hàng": o.customer_name or ALL_CUSTOMERS, "Tên SY": o.sy_item,
            "Gia công / tính năng": o.treatment, "Quy trình": o.process, "Giá (đ/m)": o.price,
            "Ngày cập nhật": f"{o.updated_on:%d/%m/%Y}" if o.updated_on else ""}  # fmt: skip


def _request_dialog(page: BasePage, ctx: QuoteContext, kind: QuoteKind | None, target: str, index: int,
                    treatment: str = "") -> None:  # fmt: skip
    """UC-87: the request carries the data of the document; Sales add a message."""
    user = get_current_user()

    @st.dialog("Yêu cầu báo giá", width="medium")
    def dialog() -> None:
        set_current_user(user)
        if not ctx.doc_id:
            st.warning("Hãy lưu nháp phiếu trước khi gửi yêu cầu báo giá.", icon="⚠️")
            return
        st.write(
            f"Gửi ngành TCDN báo giá cho **{target}** (mã vải {ctx.tcfno or '—'}, khách hàng {ctx.customer or '—'})."
        )
        sy = st.text_input("Tên hàng SY (nếu biết)", max_chars=60, key=f"{ctx.sfx}.r.sy")
        note = st.text_area("Lời nhắn cho ngành", max_chars=500, key=f"{ctx.sfx}.r.note")
        if st.button("Gửi yêu cầu", type="primary", icon=":material/send:", key=f"{ctx.sfx}.r.send"):
            request = CreateQuoteRequestRequest(
                doc_type=ctx.doc_type, doc_id=ctx.doc_id, line_no=ctx.line_no, target=target, target_index=index,
                quote_kind=kind, tcfno=ctx.tcfno, sy_item=sy or "", customer_name=ctx.customer, treatment=treatment,
                quantity_m=ctx.quantity, sales_note=note or "",
            )  # fmt: skip
            answer = attempt(lambda: ctx.feature.create_quote_request(request))
            if answer is not None:
                set_flash(page.state, answer.message)
                st.rerun()

    dialog()


# ---- the block under the TCDN inputs ---------------------------------------------------------------------------------
def _line(page: BasePage, ctx: QuoteContext, label: str, kind: QuoteKind | None, target: str, index: int,
          price: Any, pick: dict[str, Any] | None, latest: dict[str, QuoteOptionDTO], editable: bool,
          request_target: str) -> dict[str, Any] | None:  # fmt: skip
    """One priced line: its quote, the buttons, the reason when the price differs, the newer price (BR-139)."""
    key = f"{ctx.sfx}.{target}.{index}"
    c1, c2, c3 = st.columns([5, 1.3, 1.6], vertical_alignment="center")
    c1.markdown(f"**{label}:** {_pick_text(pick)}")
    if editable:
        if c2.button("Chọn giá", icon=":material/price_check:", key=f"{key}.choose"):
            _choose_dialog(page, ctx, kind, target, index)
        if c3.button("Yêu cầu báo giá", icon=":material/send:", key=f"{key}.ask"):
            _request_dialog(page, ctx, kind, request_target, index, treatment=label)
    if pick is None:
        return None
    newer = latest.get(pick.get("code", ""))
    if newer is not None and abs(newer.price - Decimal(str(pick.get("price") or 0))) > TOLERANCE:
        st.info(f"{newer.code} có giá mới {_money(newer.price)} đ/m"
                + (f" (cập nhật {newer.updated_on:%d/%m/%Y})" if newer.updated_on else "")
                + '. Bấm "Dùng giá mới" để cập nhật.', icon="🔔")  # fmt: skip
        if editable and st.button("Dùng giá mới", key=f"{key}.newer"):
            answer = attempt(lambda: ctx.feature.pick_quote(PickQuoteRequest(code=newer.code, item=kind is None,
                                                                              tcfno=ctx.tcfno)))  # fmt: skip
            if answer is not None:
                pending = list(page.state.get(_pending_key(ctx)) or [])
                pending.append({"target": target, "index": index, "pick": answer.pick.model_dump()})
                page.state.set(_pending_key(ctx), pending)
                st.rerun()
    if kind is not None and _changed(price, pick):
        reason = st.text_input(f"Lý do sửa giá hóa chất ({label}: báo giá {_money(pick.get('price'))} đ/m)",
                               value=pick.get("reason") or "", max_chars=300, key=f"{key}.reason",
                               disabled=not editable)  # fmt: skip
        return {**pick, "reason": (reason or "").strip()}
    return {**pick, "reason": ""} if kind is not None else pick


def _carry(old: list[Any], new: list[dict[str, Any]], name_field: str) -> None:
    """A row keeps its chosen quote while it keeps its position and name."""
    for i, row in enumerate(new):
        if i < len(old) and getattr(old[i], name_field) == row.get(name_field) and getattr(old[i], "quote", None):
            row.setdefault("quote", _dump(old[i].quote))


def _apply_pending(page: BasePage, ctx: QuoteContext, values: dict[str, Any], job: bool) -> None:
    pending = page.state.pop(_pending_key(ctx), None) or []
    if job:  # "báo giá riêng" of a job line is taken by item_quote_controls
        kept = [p for p in pending if p["target"] == "extra"]
        if kept:
            page.state.set(_pending_key(ctx), kept)
        pending = [p for p in pending if p["target"] != "extra"]
    for item in pending:
        pick, index, target = item["pick"], item["index"], item["target"]
        if target == "stage" and index < len(values.get("extra_stages", [])):
            values["extra_stages"][index].update({"chemical_price": pick["price"], "quote": pick})
        elif target == "feature" and index < len(values.get("special_features", [])):
            values["special_features"][index].update({"amount": pick["price"], "quote": pick})
        elif target == "dye":
            values.update({"special_dye_chemical_price": pick["price"], "special_dye_quote": pick})
        elif target == "extra" and not job:
            items = pick.get("items") or {}
            values["extra_cost"] = {"name": f"{pick['code']} {ctx.tcfno}".strip(), **items}
            values["item_quote"] = pick
    if pending:
        page.state.set(FORCE_CALC, True)


def quote_block(page: BasePage, ctx: QuoteContext, data: Any, values: dict[str, Any] | None,
                job: bool = False) -> dict[str, Any] | None:  # fmt: skip
    """Shown under the TCDN inputs. ``values`` = what the tables return (None = read only)."""
    editable = values is not None
    if values is not None:
        values = {**values}
        values["extra_stages"] = [dict(s) for s in values.get("extra_stages", [])]
        values["special_features"] = [dict(f) for f in values.get("special_features", [])]
        _carry(data.extra_stages, values["extra_stages"], "name")
        _carry(data.special_features, values["special_features"], "name")
        if values.get("special_dye") and values.get("special_dye") == data.special_dye and data.special_dye_quote:
            values["special_dye_quote"] = _dump(data.special_dye_quote)
        if not job and data.item_quote is not None:
            values["item_quote"] = _dump(data.item_quote)
        _apply_pending(page, ctx, values, job)
    source = values or {
        "extra_stages": [s.model_dump() for s in data.extra_stages],
        "special_features": [f.model_dump() for f in data.special_features],
        "special_dye": data.special_dye, "special_dye_chemical_price": data.special_dye_chemical_price,
        "special_dye_quote": _dump(data.special_dye_quote), "item_quote": _dump(getattr(data, "item_quote", None)),
        "extra_cost": data.extra_cost.model_dump() if getattr(data, "extra_cost", None) else None,
    }  # fmt: skip
    lines: list[tuple[str, QuoteKind | None, str, int, Any, dict[str, Any] | None]] = []
    for i, s in enumerate(source.get("extra_stages", [])):
        kind = stage_kind(s.get("name", ""))
        if kind is not None:
            lines.append((f"{s['name']} (dòng {i + 1})", kind, "stage", i, s.get("chemical_price"), s.get("quote")))
    for i, f in enumerate(source.get("special_features", [])):
        if f.get("name"):
            lines.append((f"Tính năng {f['name']}", QuoteKind.FEATURE, "feature", i, f.get("amount"), f.get("quote")))
    if source.get("special_dye"):
        lines.append((f"Thuốc nhuộm {source['special_dye']}", QuoteKind.DYE, "dye", 0,
                      source.get("special_dye_chemical_price"), source.get("special_dye_quote")))  # fmt: skip
    if not job:
        lines.append((EXTRA, None, "extra", 0, None, source.get("item_quote")))
    if not lines:
        return values
    st.markdown("**💲 Giá từ báo giá ngành TCDN**")
    latest = _latest(ctx, {kind for _, kind, *_ in lines if kind is not None and editable})
    for label, kind, target, index, price, pick in lines:
        updated = _line(page, ctx, label, kind, target, index, price, pick, latest, editable,
                        label.split(" (dòng")[0] if target != "extra" else EXTRA)  # fmt: skip
        if values is None or updated is None:
            continue
        if target == "stage":
            values["extra_stages"][index]["quote"] = updated
        elif target == "feature":
            values["special_features"][index]["quote"] = updated
        elif target == "dye":
            values["special_dye_quote"] = updated
        else:
            values["item_quote"] = updated
    _open_requests(ctx)
    return values


def _latest(ctx: QuoteContext, kinds: set[QuoteKind]) -> dict[str, QuoteOptionDTO]:
    found: dict[str, QuoteOptionDTO] = {}
    for kind in kinds:
        data = attempt(lambda k=kind: ctx.feature.list_quote_options(QuoteOptionsRequest(kind=k)))  # type: ignore[misc]
        if data is not None:
            found |= {o.code: o for o in data.options}
    return found


def _open_requests(ctx: QuoteContext) -> None:
    if not ctx.doc_id:
        return
    data = attempt(lambda: ctx.feature.list_quote_requests(QuoteRequestListRequest(doc_id=ctx.doc_id)))
    if data is None:
        return
    rows = [r for r in data.rows if r.line_no == ctx.line_no or ctx.doc_type == ReviewDocType.COSTSHEET]
    waiting = [r for r in rows if r.status in OPEN]
    if waiting:
        st.warning("Đang chờ ngành TCDN báo giá: " + ", ".join(f"{r.request_no} ({r.target}, {r.status.value})"
                                                               for r in waiting), icon="⏳")  # fmt: skip
    for r in rows:
        if r.status == QuoteRequestStatus.REJECTED:
            st.error(f"Ngành TCDN từ chối {r.request_no} ({r.target}): {r.reject_reason}", icon="⛔")


def item_quote_controls(page: BasePage, ctx: QuoteContext, pick: QuotePickDTO | None,
                        editable: bool) -> tuple[dict[str, Any] | None, bool]:  # fmt: skip
    """Screen 8 "Báo giá riêng từng mặt hàng" (BR-143): (pick, the 7 items must be replaced by it)."""
    pending = page.state.pop(_pending_key(ctx), None) or []
    chosen = next((p["pick"] for p in pending if p["target"] == "extra"), None)
    if chosen is not None:
        page.state.set(FORCE_CALC, True)
    current = chosen or _dump(pick)
    c1, c2, c3 = st.columns([5, 1.3, 1.6], vertical_alignment="center")
    c1.markdown(f"**Báo giá từng mặt hàng:** {_pick_text(current)}")
    if editable:
        if c2.button("Chọn giá", icon=":material/price_check:", key=f"{ctx.sfx}.item.choose"):
            _choose_dialog(page, ctx, None, "extra", 0)
        if c3.button("Yêu cầu báo giá", icon=":material/send:", key=f"{ctx.sfx}.item.ask"):
            _request_dialog(page, ctx, None, EXTRA, 0)
    _open_requests(ctx)
    return current, chosen is not None
