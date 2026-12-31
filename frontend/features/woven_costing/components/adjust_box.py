"""2026-12-30 (BR-242..BR-245, UC-115, UC-119): what a sales file left to adjust, on the upload box (Screen 1) and on
the draft (Screen 2); the header cells sales choose before a draft is made; the yarn names that may be one yarn."""

from collections.abc import Sequence
from typing import Any

from backend.features.woven_costing import WovenCostingController
from backend.features.woven_costing.dto.common_dto import AdjustAction, AdjustKind, Market, OrderType, SaleForm
from backend.features.woven_costing.dto.costsheet_dto import CostsheetResponse
from backend.features.woven_costing.dto.costsheet_import_dto import (
    AdjustItemDTO,
    CostsheetImportResponse,
    HeaderChoiceDTO,
    NamePairDTO,
)
from backend.features.woven_costing.dto.standard_dto import (
    ResolveAdjustmentRequest,
    SaveYarnNamesRequest,
    YarnNameInputDTO,
)
from frontend.core.base_page import BasePage
from frontend.features.woven_costing.components.costsheet_request import build_input_request
from frontend.features.woven_costing.components.errors import attempt
from frontend.features.woven_costing.components.flash import set_flash
from frontend.features.woven_costing.components.i18n import data_table, st
from frontend.features.woven_costing.components.labels import dec, enum_values, num, text
from frontend.features.woven_costing.components.numbers import number_text
from frontend.features.woven_costing.components.working import WORKING, replace_working

K = AdjustKind
SIDES = {"WARP": "Dọc", "WEFT": "Ngang"}
ORDER = (K.NEW_FABRIC, K.FILE_YARN, K.MISSING_YARN, K.NO_PRICE, K.NOT_IN_LIST, K.BAD_CELL)
RESOLVE = "cs.resolve_item"  # (item id, action, line): run once every cell of the page is read
HEADER_BOXES = (
    ("market", "Thị trường", Market),
    ("order_type", "Loại đơn hàng", OrderType),
    ("sale_form", "Hình thức bán", SaleForm),
)


def _todo(item: AdjustItemDTO, job: bool) -> str:
    if item.kind == K.NEW_FABRIC:
        return "Nhờ SO / PD nhập mã này; app tự lấy số của mã khi có"
    if item.kind == K.FILE_YARN:
        return "Chọn đúng sợi của phiếu hoặc Bỏ" if job else "Dùng giá cho sợi của phiếu hoặc Bỏ"
    if item.kind == K.MISSING_YARN:
        return "Kiểm tra lại rồi bấm Đã xử lý" if job else "Nhập giá ở thẻ Sợi"
    if item.kind == K.NO_PRICE:
        return "Nhập giá ở thẻ Sợi"
    return "Chọn / nhập lại ô này rồi bấm Đã xử lý"


def _content(item: AdjustItemDTO) -> str:
    return item.yarn_name or item.label


def adjust_table(rows: Sequence[AdjustItemDTO], key: str, *, job: bool = False) -> None:
    data_table(
        [
            {
                "Loại": text(i.kind),
                "Ô trong file": i.cell,
                "Hướng": SIDES.get(text(i.direction), ""),
                "Nội dung": _content(i),
                "Trong file ghi": i.in_file,
                "Giá trong file (đ/kg)": number_text(i.price) if i.price else "",
                "Việc cần làm": _todo(i, job),
            }
            for i in sorted(rows, key=lambda i: ORDER.index(i.kind))
        ],
        key=key,
        column_config={
            "Loại": st.column_config.TextColumn("Loại", width="medium"),
            "Ô trong file": st.column_config.TextColumn("Ô trong file", width="small"),
            "Hướng": st.column_config.TextColumn("Hướng", width="small"),
            "Trong file ghi": st.column_config.TextColumn("Trong file ghi", width="medium"),
            "Việc cần làm": st.column_config.TextColumn("Việc cần làm", width="large"),
        },
    )


# ---- Screen 1 --------------------------------------------------------------------------------------------------------
def header_choice(result: CostsheetImportResponse, key: str, current: HeaderChoiceDTO | None = None) -> HeaderChoiceDTO:
    """BR-242 / BR-245: the sale form is always offered, the other cells only when the file has nothing usable."""
    chosen: dict[str, Any] = {}
    kept = current or HeaderChoiceDTO()
    with st.container(horizontal=True, gap="small", vertical_alignment="bottom"):
        for field, label, enum_cls in HEADER_BOXES:
            before = getattr(kept, field)
            if field != "sale_form" and field not in result.needs and not before:
                continue
            options = enum_values(enum_cls)
            shown = before or (getattr(result, field) if field not in result.needs else "")
            picked = st.selectbox(label, options, index=options.index(shown) if shown in options else None,
                                  placeholder="Chọn", key=f"{key}.{field}")  # fmt: skip
            read = getattr(result, field)
            chosen[field] = picked or "" if before or picked != read else ""
        if "order_meters" in result.needs or kept.order_meters:
            meters = st.number_input("Số lượng (m)", min_value=0.0, step=100.0, value=num(kept.order_meters),
                                     key=f"{key}.meters")  # fmt: skip
            chosen["order_meters"] = dec(meters) or None
    return HeaderChoiceDTO(**chosen)


def name_pairs_box(
    page: BasePage, feature: WovenCostingController, result: CostsheetImportResponse, key: str, *, is_so: bool
) -> None:
    """UC-115: names of the file and of the code with the same counts."""
    rows: Sequence[NamePairDTO] = result.name_pairs
    if not rows:
        return
    st.markdown("**Tên sợi nghi là một** (cùng chi số, chỉ khác cách ghi)")
    picked = data_table(
        [
            {
                "Hướng": SIDES.get(text(p.direction), ""),
                "Tên trong file": p.file_name,
                "Tên ở mã vải": p.app_name,
                "Trạng thái": f"{text(p.status)}{': ' + p.reason if p.reason else ''}" if p.status else "",
            }
            for p in rows
        ],
        selection="multi",
        key=f"{key}.grid",
    )
    label = "Cùng một sợi" if is_so else "Gửi SO xác nhận"
    if st.button(label, icon=":material/link:", key=f"{key}.send", disabled=not picked):
        pairs = [YarnNameInputDTO(name_a=str(p["Tên trong file"]), name_b=str(p["Tên ở mã vải"])) for p in picked]
        request = SaveYarnNamesRequest(pairs=pairs, tcfno=result.tcfno, file_name=result.file_name)
        done = attempt(lambda: feature.save_yarn_names(request))
        if done is not None:
            st.success(done.message, icon="✅")
            st.caption('SO xác nhận xong, bấm "Kiểm tra file" lại: không cần sửa file.')


# ---- Screen 2 --------------------------------------------------------------------------------------------------------
def adjust_box(page: BasePage, w: CostsheetResponse) -> None:
    """The box at the top of a draft; the click is only noted, ``run_resolve`` does it once every cell is read."""
    if not w.adjustments:
        return
    job = text(w.input.sale_form) == SaleForm.WEAVING_JOB.value
    with st.container(border=True):
        st.markdown(f"**🟡 Cần điều chỉnh ({len(w.adjustments)})**")
        st.caption("Giá trên phiếu là tạm tính. Xử lý hết các dòng dưới đây thì mới gửi duyệt được.")
        adjust_table(w.adjustments, page.key(f"adj.table.{w.id}"), job=job)
        waiting = (K.NEW_FABRIC, K.NO_PRICE) if job else (K.NEW_FABRIC, K.NO_PRICE, K.MISSING_YARN)
        rows = {i.id: i for i in w.adjustments if i.kind not in waiting}
        if not w.editable or not rows:
            return
        names = {i.id: f"{text(i.kind)}: {i.in_file or _content(i)}{f' (ô {i.cell})' if i.cell else ''}"
                 for i in rows.values()}  # fmt: skip
        with st.container(horizontal=True, gap="small", vertical_alignment="bottom"):
            chosen = st.selectbox("Mục cần xử lý", list(names), format_func=lambda i: names[i],
                                  key=page.key(f"adj.pick.{w.id}.{len(names)}"))  # fmt: skip
            item = rows[chosen or next(iter(rows))]
            line = None
            if item.kind == K.FILE_YARN:
                lines = {y.seq: f"{y.seq}. {y.yarn_name}" for y in w.yarn_lines if y.direction == item.direction}
                empty = [y.seq for y in w.yarn_lines if y.direction == item.direction and not y.price_input]
                start = list(lines).index(empty[0]) if empty else 0
                line = st.selectbox("Sợi của phiếu", list(lines), index=start, format_func=lambda s: lines[s],
                                    key=page.key(f"adj.line.{item.id}"))  # fmt: skip
                use = "Đúng là sợi này" if job else "Dùng giá này cho sợi đã chọn"
                if st.button(use, type="primary", icon=":material/check:", key=page.key(f"adj.use.{item.id}")):
                    page.state.set(RESOLVE, (item.id, AdjustAction.USE, line))
            done = "Bỏ" if item.kind == K.FILE_YARN else "Đã xử lý"
            if st.button(done, icon=":material/done:", key=page.key(f"adj.done.{item.id}")):
                page.state.set(RESOLVE, (item.id, AdjustAction.DONE, None))


def run_resolve(page: BasePage, feature: WovenCostingController, w: CostsheetResponse, values: dict[str, Any]) -> bool:
    """UC-119: True when a click was handled on this run."""
    asked = page.state.pop(RESOLVE)
    if asked is None:
        return False
    item_id, action, line = asked
    shown = page.state.get(WORKING, w)
    request = ResolveAdjustmentRequest(costsheet_id=str(w.id), item_id=item_id, action=action, line_seq=line,
                                       input=build_input_request(w, values), data_stamp=shown.data_stamp)  # fmt: skip
    done = attempt(lambda: feature.resolve_adjustment(request))
    if done is not None:
        replace_working(page.state, done)
        set_flash(page.state, done.message)
        st.rerun()
    return True
