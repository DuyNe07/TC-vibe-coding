"""Window "Gửi email" (extension 2026-12-03, UC-94, BR-156): people of the app with an address, other addresses, CC
and a message; the file of the screen is attached. "Gửi email" sends at once (no second confirmation)."""

from collections.abc import Callable

from pydantic import ValidationError as PydanticValidationError

from backend.core.base import EmptyRequest
from backend.core.current_user import get_current_user, set_current_user
from backend.core.exceptions import AppError
from backend.features.woven_costing import WovenCostingController
from backend.features.woven_costing.dto.email_dto import SendManualEmailRequest
from frontend.core.base_page import BasePage
from frontend.features.woven_costing.components.errors import show_error_list
from frontend.features.woven_costing.components.flash import set_flash, with_mail
from frontend.features.woven_costing.components.i18n import st

Builder = Callable[[list[str], list[str], list[str], str], SendManualEmailRequest]


def split_addresses(text: str) -> list[str]:
    return [a.strip() for a in text.replace(";", ",").replace("\n", ",").split(",") if a.strip()]


def email_dialog(page: BasePage, feature: WovenCostingController, key: str, title: str, build: Builder) -> None:
    """Open the window; ``build(usernames, addresses, cc, message)`` makes the request of the screen's file."""
    user = get_current_user()  # the dialog reruns alone: keep who sends

    @st.dialog(f"Gửi email – {title}", width="large")
    def _dialog() -> None:
        set_current_user(user)
        try:
            people = feature.list_email_recipient_options(EmptyRequest()).rows
        except AppError as exc:
            show_error_list(exc)
            return
        labels = {f"{p.display_name} <{p.email}>": p.username for p in people}
        chosen = st.multiselect("Người nhận trong ứng dụng", list(labels), key=f"{key}.people",
                                placeholder="Chọn người đã có email")  # fmt: skip
        others = st.text_input("Email khác (cách nhau dấu ; hoặc ,)", key=f"{key}.others",
                               placeholder="ví dụ: khach@abc.com; ten@thanhcong.com.vn")  # fmt: skip
        cc = st.text_input("CC (không bắt buộc)", key=f"{key}.cc")
        message = st.text_area("Lời nhắn (tối đa 1.000 ký tự)", max_chars=1000, key=f"{key}.message")
        st.caption("Email gửi kèm file Excel của màn hình này, từ hộp thư chung của ứng dụng.")
        with st.container(horizontal=True, gap="small"):
            send = st.button("Gửi email", type="primary", icon=":material/send:", key=f"{key}.send")
            close = st.button("Đóng", key=f"{key}.close")
        if close:
            st.rerun()
        if send:
            request = build([labels[c] for c in chosen], split_addresses(others or ""), split_addresses(cc or ""),
                            message or "")  # fmt: skip
            try:
                with st.spinner("Đang gửi email…"):
                    done = feature.send_manual_email(request)
            except AppError as exc:
                show_error_list(exc)
                return
            except PydanticValidationError:
                st.error("Lời nhắn tối đa 1.000 ký tự.", icon="⛔")
                return
            set_flash(page.state, *with_mail(done))
            st.rerun()

    _dialog()
