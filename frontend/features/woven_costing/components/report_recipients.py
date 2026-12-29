"""Recipients of the revenue report e-mail (extension 2026-12-28): the window "Email sẽ gửi cho" of Screen 11 (UC-113,
BR-227) and the box "Người nhận báo cáo doanh thu" of Screen 16 (UC-112, BR-226)."""

from collections.abc import Callable, Sequence
from typing import Any

from pydantic import ValidationError as PydanticValidationError

from backend.core.base import EmptyRequest
from backend.core.current_user import get_current_user, set_current_user
from backend.core.exceptions import AppError, InvalidInputError
from backend.features.woven_costing import WovenCostingController
from backend.features.woven_costing.dto.email_dto import (
    ReportRecipientLineDTO,
    ReportRecipientSettingDTO,
    ResetReportRecipientsRequest,
    SaveReportRecipientsRequest,
)
from backend.features.woven_costing.dto.revenue_dto import RevenueReportRequest
from frontend.features.woven_costing.components.dialogs import confirm_dialog
from frontend.features.woven_costing.components.email_dialog import split_addresses
from frontend.features.woven_costing.components.errors import attempt, show_error_list
from frontend.features.woven_costing.components.flash import set_flash, show_flash
from frontend.features.woven_costing.components.i18n import data_table, editable_table, panel, st, tr
from frontend.features.woven_costing.components.numbers import local_dt
from frontend.features.woven_costing.components.woven_page import WovenPage

ALL, ONLY_ME = "all", "me"
SAVED = "report_recipients.saved"  # message shown inside the box of Screen 16
NO_OWN_EMAIL = 'Bạn chưa có email trong ứng dụng. Điền ở "Email của tôi" (Việc chờ tôi).'


# ---- Screen 11: the window before saving / recalculating / locking ----------------------------------------------------
def recipients_dialog(
    page: WovenPage, feature: WovenCostingController, request: RevenueReportRequest, *, key: str, title: str,
    question: str, hint: str, send_label: str, skip_label: str,
    action: Callable[[list[str]], tuple[str, Sequence[str]]],
) -> None:  # fmt: skip
    """``action(keys)`` does the work with the people still ticked ([] = no e-mail) -> (message, warnings)."""
    user = get_current_user()  # the dialog reruns on its own: keep who clicked
    round_key, preset_key = f"{key}.round", f"{key}.preset"
    page.state.set(round_key, page.state.get(round_key, 0) + 1)  # each opening starts with everybody ticked
    page.state.set(preset_key, ALL)

    @st.dialog(title, width="large")
    def _dialog() -> None:
        set_current_user(user)
        st.write(question)
        found = attempt(lambda: feature.get_report_recipients(request))
        if found is None:
            return
        with st.container(horizontal=True, gap="small"):
            only_me = st.button("Chỉ gửi cho tôi", icon=":material/person:", key=f"{key}.me")
            everyone = st.button("Chọn lại tất cả", icon=":material/group:", key=f"{key}.all")
        me = found.lines[0]
        if only_me and me.note:
            st.warning(NO_OWN_EMAIL, icon="⚠️")
        elif only_me or everyone:
            page.state.set(preset_key, ONLY_ME if only_me else ALL)
            page.state.set(round_key, page.state.get(round_key, 0) + 1)
        keys = _pick(found.lines, page.state.get(preset_key, ALL), f"{key}.table.{page.state.get(round_key, 0)}", hint)
        st.write(f"Sẽ gửi cho {len(keys)} người." if keys else "Chưa chọn ai.")
        with st.container(horizontal=True, gap="small"):
            send = st.button(send_label, type="primary", icon=":material/send:", key=f"{key}.send", disabled=not keys)
            skip = st.button(skip_label, key=f"{key}.skip")
            close = st.button("Đóng", key=f"{key}.close")
        if close:
            st.rerun()
        if send or skip:
            try:
                with st.spinner("Đang xử lý, vui lòng chờ…"):
                    message, warnings = action(keys if send else [])
            except AppError as exc:
                show_error_list(exc)
                return
            except PydanticValidationError as exc:
                show_error_list(InvalidInputError.from_pydantic(exc))
                return
            set_flash(page.state, message, warnings)
            st.rerun()

    _dialog()


def _pick(lines: Sequence[ReportRecipientLineDTO], preset: str, key: str, hint: str) -> list[str]:
    """The people who can receive it, with a tick; the others below with the reason. Returns the ticked keys."""
    open_lines = [x for x in lines if not x.note]
    blocked = [x for x in lines if x.note and not x.me]
    st.caption(hint)
    rows = [{"_i": n, "Gửi": x.me if preset == ONLY_ME else x.checked,
             "Họ tên": tr(f"{x.name} (tôi)") if x.me else x.name, "Email": x.email, "Nhận dạng": "CC" if x.cc else tr("Người nhận")}
            for n, x in enumerate(open_lines)]  # fmt: skip
    picked: list[str] = []
    if rows:
        edited = editable_table(
            rows, key=key, column_order=["Gửi", "Họ tên", "Email", "Nhận dạng"],
            column_config={"Gửi": st.column_config.CheckboxColumn("Gửi", width="small")},
            disabled=["Họ tên", "Email", "Nhận dạng"],
        )  # fmt: skip
        picked = [open_lines[int(r["_i"])].key for r in edited if r.get("Gửi")]
    if blocked:
        st.caption("Không nhận được: " + "; ".join(f"{x.name} ({tr(x.note)})" for x in blocked) + ".")
    return picked


# ---- Screen 16: the list of each department ---------------------------------------------------------------------------
def report_recipients_box(page: WovenPage, feature: WovenCostingController) -> None:
    with panel("Người nhận báo cáo doanh thu", icon="📊",
               description="Danh sách mặc định của từng ngành. Khi ngành lưu, tính lại hoặc chốt báo cáo, app hiện "
                           "danh sách này để kiểm tra và bớt người trước khi gửi."):  # fmt: skip
        show_flash(page.state, SAVED)
        data = attempt(lambda: feature.list_report_recipients(EmptyRequest()))
        if data is None:
            return
        names = {p.username: p.display_name for p in data.people}
        labels = {p.username: f"{p.display_name} ({p.username})" + ("" if p.email else f" – {tr('chưa có email')}")
                  for p in data.people}  # fmt: skip

        def people(users: Sequence[str], addresses: Sequence[str]) -> str:
            return ", ".join([*(names.get(u, u) for u in users), *addresses])

        picked = data_table(
            [{"id": r.department.value, "Ngành": r.department.value, "Người nhận": people(r.to_users, r.to_addresses),
              "CC": people(r.cc_users, r.cc_addresses), "Đang dùng": "Danh sách đã cài" if r.configured else "Theo vai trò",
              "Người sửa": r.updated_by_name, "Ngày sửa": f"{local_dt(r.updated_at):%d/%m/%Y %H:%M}" if r.updated_at else ""} for r in data.rows],
            selection="single", key=page.key("report_recipients.grid"),
            column_order=["Ngành", "Người nhận", "CC", "Đang dùng", "Người sửa", "Ngày sửa"],
        )  # fmt: skip
        st.caption("Chọn 1 ngành để cài người nhận. Có tên ở đây chỉ để nhận email, không thêm quyền trong ứng dụng.")
        row = next((r for r in data.rows if picked and r.department.value == picked[0]["id"]), None)
        if row is not None:
            _edit(page, feature, row, labels)


def _edit(
    page: WovenPage, feature: WovenCostingController, row: ReportRecipientSettingDTO, labels: dict[str, str]
) -> None:
    name = row.department.value
    form = page.key(f"report_recipients.{name}.save")
    stamp = page.state.opened_with(form, row.data_stamp)
    base = page.key(f"report_recipients.{name}.{stamp}")  # a saved list is drawn again from its new values
    by_label = {label: username for username, label in labels.items()}
    options = sorted(by_label)

    def usernames(chosen: Any) -> list[str]:
        return [by_label[c] for c in chosen or []]

    st.markdown(f"**Ngành {name}**")
    to = st.multiselect("Người nhận *", options, default=[labels[u] for u in row.to_users if u in labels],
                        key=f"{base}.to", placeholder="Chọn người")  # fmt: skip
    to_more = st.text_input("Địa chỉ khác (cách nhau dấu ;)", value="; ".join(row.to_addresses), key=f"{base}.to_more",
                            placeholder="ten@thanhcong.com.vn")  # fmt: skip
    cc = st.multiselect("CC", options, default=[labels[u] for u in row.cc_users if u in labels], key=f"{base}.cc",
                        placeholder="Chọn người")  # fmt: skip
    cc_more = st.text_input("Địa chỉ CC khác (cách nhau dấu ;)", value="; ".join(row.cc_addresses),
                            key=f"{base}.cc_more", placeholder="ten@thanhcong.com.vn")  # fmt: skip
    with st.container(horizontal=True, gap="small"):
        save = st.button("Lưu danh sách", type="primary", icon=":material/save:", key=form)
        reset = st.button("Dùng lại theo vai trò", icon=":material/undo:", key=page.key("report_recipients.reset"),
                          disabled=not row.configured)  # fmt: skip
    if save:
        done = attempt(lambda: feature.save_report_recipients(SaveReportRecipientsRequest(
            department=row.department, to_users=usernames(to), to_addresses=split_addresses(to_more or ""),
            cc_users=usernames(cc), cc_addresses=split_addresses(cc_more or ""), data_stamp=stamp)))  # fmt: skip
        if done is not None:
            set_flash(page.state, done.message, key=SAVED)
            st.rerun()
    if reset:
        request = ResetReportRecipientsRequest(department=row.department, data_stamp=stamp)
        confirm_dialog(
            page.state, page.key("report_recipients.reset_dialog"), "Dùng lại theo vai trò",
            f"Bỏ danh sách đã cài của ngành {name}? Báo cáo sẽ gửi cho người của ngành, Trưởng đơn vị và Phòng SO.",
            "Dùng lại theo vai trò",
            lambda _: (feature.reset_report_recipients(request).message, ()),
        )  # fmt: skip
