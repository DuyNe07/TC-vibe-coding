"""Box "Email của tôi" at the bottom of Screen 3 (extension 2026-12-03, UC-91, 4.37): my address and the e-mails I
receive. Collapsed by default."""

from backend.core.base import EmptyRequest
from backend.features.woven_costing import WovenCostingController
from backend.features.woven_costing.dto.email_dto import SaveMyEmailSettingsRequest
from frontend.core.base_page import BasePage
from frontend.features.woven_costing.components.errors import attempt
from frontend.features.woven_costing.components.flash import set_flash
from frontend.features.woven_costing.components.i18n import st


def my_email_box(page: BasePage, feature: WovenCostingController) -> None:
    mine = attempt(lambda: feature.get_my_email_settings(EmptyRequest()))
    if mine is None:
        return
    title = (
        f"Email của tôi: {mine.email}" if mine.email else "Email của tôi: chưa có (bạn chưa nhận email của ứng dụng)"
    )
    with st.expander(title, icon="📧", expanded=False):
        email = st.text_input("Email công ty", value=mine.email, max_chars=254, key=page.key("my_email"),
                              placeholder="ten@thanhcong.com.vn")  # fmt: skip
        st.caption('Bỏ tick loại email bạn không muốn nhận. Email gửi bằng tay (nút "Gửi email") luôn tới bạn.')
        columns = st.columns(2)
        keep = {t.code: columns[n % 2].checkbox(t.label, value=t.enabled, key=page.key(f"my_email.{t.code}"))
                for n, t in enumerate(mine.types)}  # fmt: skip
        copy = st.checkbox("Nhận bản sao khi tôi gửi duyệt", value=mine.copy_on_submit, key=page.key("my_email.copy"),
                           help="Khi bạn bấm gửi duyệt costsheet / phiếu gia công, bạn cũng nhận email chờ duyệt.")  # fmt: skip
        if st.button("Lưu", type="primary", icon=":material/save:", key=page.key("my_email.save")):
            done = attempt(lambda: feature.save_my_email_settings(SaveMyEmailSettingsRequest(
                email=email or "", disabled=[code for code, on in keep.items() if not on], copy_on_submit=copy)))  # fmt: skip
            if done is not None:
                set_flash(page.state, done.message)
                st.rerun()
