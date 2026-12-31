"""2026-12-30 (UC-116..UC-118): Screen 4 - the standard source of the fabric codes and the tab "Tên sợi tương đương"."""

from collections.abc import Sequence
from typing import Any

from backend.features.woven_costing import WovenCostingController
from backend.features.woven_costing.dto.common_dto import (
    FabricSource,
    StandardStatus,
    YarnNameAction,
    YarnPairStatus,
)
from backend.features.woven_costing.dto.fabric_dto import FabricRowDTO, StandardHistoryDTO
from backend.features.woven_costing.dto.standard_dto import (
    DecideYarnNameRequest,
    ListYarnNamesRequest,
    SaveStandardSourcesRequest,
    SaveYarnNamesRequest,
    StandardPickDTO,
    YarnNameInputDTO,
)
from frontend.core.base_page import BasePage
from frontend.features.woven_costing.components.dialogs import ActionResult, confirm_dialog
from frontend.features.woven_costing.components.errors import attempt
from frontend.features.woven_costing.components.flash import set_flash
from frontend.features.woven_costing.components.i18n import data_table, format_datetime, format_number, st
from frontend.features.woven_costing.components.labels import enum_values, text
from frontend.features.woven_costing.components.numbers import local_dt

GRID_REV = "fab.standard_rev"  # +1 after saving: the ticks are cleared
NAMES_REV = "fab.names_rev"
MARKS = {
    StandardStatus.OPEN.value: "🟡",
    StandardStatus.NAMES.value: "🟡",
    StandardStatus.REVIEW.value: "🟡",
    StandardStatus.MISSING.value: "🔴",
}
SOURCES = (FabricSource.WFX, FabricSource.PEACE)


def standard_cells(r: FabricRowDTO) -> dict[str, Any]:
    status = text(r.standard_status)
    return {
        "Nguồn chuẩn": text(r.standard) if r.standard else "",
        "Tình trạng": f"{MARKS.get(status, '')} {status}".strip(),
        "Lệch định mức (%)": float(r.gap_pct) if r.gap_pct is not None else None,
        "Người chốt": r.decided_by_name,
        "Ngày chốt": format_datetime(r.decided_at) if r.decided_at else "",
    }


def standard_buttons(page: BasePage, feature: WovenCostingController, rows: Sequence[FabricRowDTO]) -> None:
    """UC-118: "Chốt WFX" / "Chốt Peace" for the ticked codes (only codes kept in both sources count)."""
    both = [r for r in rows if all(s.value in r.sources for s in SOURCES)]
    for source in SOURCES:
        label = f"Chốt {source.value}" + (f" ({len(both)})" if both else "")
        if st.button(label, icon=":material/task_alt:", key=page.key(f"standard.{source.value}"), disabled=not both,
                     help="Mọi phiếu mới của mã đã chốt dùng nguồn này. Phiếu đã có không tự đổi."):  # fmt: skip
            _save(page, feature, both, source)


def _save(page: BasePage, feature: WovenCostingController, rows: list[FabricRowDTO], source: FabricSource) -> None:
    picks = [StandardPickDTO(tcfno=r.tcfno, source=source, seen_choice_id=r.choice_id) for r in rows]

    def done(message: str) -> None:
        page.state.set(GRID_REV, int(page.state.get(GRID_REV, 0)) + 1)
        set_flash(page.state, message)

    def confirmed(reason: str | None) -> ActionResult:
        saved = feature.save_standard_sources(
            SaveStandardSourcesRequest(picks=picks, reason=reason or "", confirm_missing=True)
        )
        page.state.set(GRID_REV, int(page.state.get(GRID_REV, 0)) + 1)
        return saved.message, []

    changed = [r.tcfno for r in rows if r.choice_id and r.standard != source]
    if changed:
        confirm_dialog(page.state, page.key("standard.change"), "Đổi nguồn chuẩn",
                       f"Đổi nguồn chuẩn sang {source.value} cho: {', '.join(changed)}?", "Lưu nguồn chuẩn", confirmed,
                       reason_label="Lý do đổi nguồn (ít nhất 5 ký tự)")  # fmt: skip
        return
    saved = attempt(lambda: feature.save_standard_sources(SaveStandardSourcesRequest(picks=picks)))
    if saved is None:
        return
    if saved.need_confirm:
        confirm_dialog(page.state, page.key("standard.missing"), "Nguồn đang thiếu số",
                       f"Vẫn chốt {source.value} cho {len(rows)} mã?", "Lưu nguồn chuẩn", confirmed,
                       notes=saved.need_confirm)  # fmt: skip
        return
    done(saved.message)
    st.rerun()


def standard_history(rows: Sequence[StandardHistoryDTO], key: str) -> None:
    if not rows:
        return
    st.markdown("**Lịch sử chốt nguồn chuẩn**")
    data_table(
        [{"Nguồn": text(r.source), "Người chốt": r.decided_by_name,
          "Ngày chốt": local_dt(r.decided_at) if r.decided_at else None, "Lý do": r.reason} for r in rows],
        key=key,
        column_config={"Ngày chốt": st.column_config.DatetimeColumn("Ngày chốt", format="DD/MM/YYYY HH:mm")},
    )  # fmt: skip


# ---- UC-116, UC-117 --------------------------------------------------------------------------------------------------
def answer_buttons(page: BasePage, feature: WovenCostingController, pair_id: str, names: str, key: str) -> None:
    """SO answers one waiting pair (Screen 3 and Screen 4)."""

    def answer(action: YarnNameAction, reason: str = "") -> str:
        return feature.decide_yarn_name(DecideYarnNameRequest(pair_id=pair_id, action=action, reason=reason)).message

    yes = st.button("Cùng một sợi", type="primary", icon=":material/link:", key=f"{key}.yes", disabled=not pair_id)
    no = st.button("Khác sợi", icon=":material/link_off:", key=f"{key}.no", disabled=not pair_id)
    if yes:
        message = attempt(lambda: answer(YarnNameAction.ACCEPT))
        if message is not None:
            page.state.set(NAMES_REV, int(page.state.get(NAMES_REV, 0)) + 1)
            set_flash(page.state, message)
            st.rerun()
    if no:
        confirm_dialog(page.state, f"{key}.reject", "Khác sợi", f"Trả lời khác sợi: {names}?", "Khác sợi",
                       lambda reason: (answer(YarnNameAction.REJECT, reason or ""), []),
                       reason_label="Lý do (ít nhất 5 ký tự)")  # fmt: skip


def yarn_names_tab(page: BasePage, feature: WovenCostingController, *, is_so: bool) -> None:
    st.caption("App đã tự nhận tên chỉ khác độ săn, dấu cách, dấu gạch và WHITE C / WHITE CACBON, không cần ghép.")
    c1, c2 = st.columns([3, 2], vertical_alignment="bottom")
    keyword = c1.text_input("Tìm tên sợi", key=page.key("names.keyword"))
    status = c2.selectbox("Trạng thái", enum_values(YarnPairStatus), index=None, placeholder="Tất cả",
                          key=page.key("names.status"))  # fmt: skip
    found = feature.list_yarn_names(ListYarnNamesRequest(keyword=keyword or "", status=status))
    rev = page.state.get(NAMES_REV, 0)
    picked = data_table(
        [
            {
                "id": r.id,
                "Tên 1": r.name_a,
                "Tên 2": r.name_b,
                "Trạng thái": text(r.status),
                "Khác chi số": "Có" if r.different_count else "",
                "Mã vải": r.tcfno,
                "File": r.file_name,
                "Người gửi": r.requested_by_name,
                "Ngày gửi": local_dt(r.requested_at) if r.requested_at else None,
                "SO trả lời": r.decided_by_name,
                "Lý do": r.reason,
            }
            for r in found.rows
        ],
        column_order=["Tên 1", "Tên 2", "Trạng thái", "Khác chi số", "Mã vải", "File", "Người gửi", "Ngày gửi",
                      "SO trả lời", "Lý do"],
        column_config={"Ngày gửi": st.column_config.DatetimeColumn("Ngày gửi", format="DD/MM/YYYY HH:mm")},
        selection="single",
        key=page.key(f"names.grid.{rev}"),
        empty_message="Chưa có cặp tên sợi nào.",
    )  # fmt: skip
    if not is_so:
        return
    row = picked[0] if picked else None
    state = str(row["Trạng thái"]) if row else ""
    names = f"{row['Tên 1']} = {row['Tên 2']}" if row else ""
    with st.container(horizontal=True, gap="small"):
        waiting = str(row["id"]) if row and state == YarnPairStatus.WAITING.value else ""
        answer_buttons(page, feature, waiting, names, page.key("names.answer"))
        remove = st.button("Bỏ ghép", icon=":material/delete:", key=page.key("names.remove"),
                           disabled=state != YarnPairStatus.ACTIVE.value)  # fmt: skip
    if remove and row is not None:
        confirm_dialog(
            page.state, page.key("names.remove_dialog"), "Bỏ ghép", f"Bỏ ghép {names}? Phiếu đã có không đổi.", "Bỏ ghép",
            lambda _: (feature.decide_yarn_name(
                DecideYarnNameRequest(pair_id=str(row["id"]), action=YarnNameAction.REMOVE)).message, []),
        )  # fmt: skip
    with st.expander("Thêm cặp tên sợi", icon=":material/add_link:"):
        c1, c2 = st.columns(2)
        a = c1.text_input("Tên thứ nhất", max_chars=200, key=page.key(f"names.a.{rev}"))
        b = c2.text_input("Tên thứ hai", max_chars=200, key=page.key(f"names.b.{rev}"))
        sure = st.checkbox("Tôi xác nhận đây là cùng một sợi dù khác chi số", key=page.key(f"names.sure.{rev}"))
        if st.button("Ghép hai tên này", type="primary", icon=":material/link:", key=page.key("names.add")):
            request = SaveYarnNamesRequest(pairs=[YarnNameInputDTO(name_a=a or "", name_b=b or "")],
                                           confirm_different=sure)  # fmt: skip
            done = attempt(lambda: feature.save_yarn_names(request))
            if done is not None:
                page.state.set(NAMES_REV, int(rev) + 1)
                set_flash(page.state, done.message)
                st.rerun()


def open_caption(count: int) -> None:
    if count:
        st.warning(f"Còn {format_number(count)} mã chưa chốt nguồn chuẩn. Lọc \"Chưa chốt\" để xem, mã lệch nhiều nhất "
                   "ở trên.", icon="🟡")  # fmt: skip
