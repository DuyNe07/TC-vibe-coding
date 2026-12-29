"""Screen 16 - Email người nhận (extension 2026-12-03, UC-90, BR-153): the company address of every user of the app."""

from backend.core.base import EmptyRequest
from backend.core.gateway import gateway
from backend.features.woven_costing import WovenCostingController
from backend.features.woven_costing.dto.email_dto import DeleteRecipientEmailRequest, SaveRecipientEmailRequest
from frontend.features.woven_costing.components.dialogs import confirm_dialog
from frontend.features.woven_costing.components.errors import attempt
from frontend.features.woven_costing.components.flash import set_flash, show_flash
from frontend.features.woven_costing.components.i18n import data_table, st, stat_row
from frontend.features.woven_costing.components.numbers import local_dt
from frontend.features.woven_costing.components.report_recipients import report_recipients_box
from frontend.features.woven_costing.components.woven_page import WovenPage


class RecipientEmailPage(WovenPage):
    title = "Email người nhận · Recipient emails"
    icon = "📧"
    slug = "email-nguoi-nhan"
    menu_group = "Phòng SO · SO department"
    description = (
        "Email công ty của từng người dùng ứng dụng: app gửi thông báo duyệt, trả lại, yêu cầu tới các địa chỉ này."
    )

    def render(self) -> None:
        show_flash(self.state)
        feature = gateway.open(WovenCostingController)
        data = attempt(lambda: feature.list_recipient_emails(EmptyRequest()))
        if data is None:
            return
        missing = [r for r in data.rows if not r.email]
        stat_row([("Người dùng", len(data.rows)), ("Đã có email", len(data.rows) - len(missing)),
                  ("Chưa có email", len(missing))])  # fmt: skip
        st.caption('Chọn 1 dòng để sửa hoặc xoá email. Mỗi người cũng tự điền được ở ô "Email của tôi" (Việc chờ tôi).')
        picked = data_table(
            [{"id": r.username, "Họ tên": r.display_name, "Tài khoản": r.username, "Vai trò": r.roles,
              "Email": r.email or "— chưa có —", "Người sửa": r.updated_by_name, "Ngày sửa": local_dt(r.updated_at)}
             for r in data.rows],
            selection="single", key=self.key("grid"),
            column_order=["Họ tên", "Tài khoản", "Vai trò", "Email", "Người sửa", "Ngày sửa"],
            column_config={"Ngày sửa": st.column_config.DatetimeColumn(format="DD/MM/YYYY HH:mm")},
            empty_message="Chưa có người dùng nào được cấp vai trò của ứng dụng.",
        )  # fmt: skip
        one = next((r for r in data.rows if picked and r.username == picked[0]["id"]), None)
        if one is not None:
            box = self.key(f"email.{one.username}")
            stamp = self.state.opened_with(box, one.data_stamp)
            email = st.text_input(f"Email của {one.display_name}", value=one.email, max_chars=254,
                                  key=box, placeholder="ten@thanhcong.com.vn")  # fmt: skip
            with st.container(horizontal=True, gap="small"):
                save = st.button("Lưu email", type="primary", icon=":material/save:", key=self.key("save"))
                delete = st.button(
                    "Xoá email", icon=":material/delete:", key=self.key("delete"), disabled=not one.email
                )
            if save:
                done = attempt(lambda: feature.save_recipient_email(
                    SaveRecipientEmailRequest(username=one.username, email=email or "", data_stamp=stamp)))  # fmt: skip
                if done is not None:
                    set_flash(self.state, done.message)
                    st.rerun()
            if delete:
                confirm_dialog(
                    self.state, self.key("delete_dialog"), "Xoá email",
                    f"Xoá email {one.email} của {one.display_name}? Người này sẽ không nhận email của ứng dụng.", "Xoá",
                    lambda _: (feature.delete_recipient_email(
                        DeleteRecipientEmailRequest(username=one.username, data_stamp=stamp)).message, ()),
                )  # fmt: skip
        with st.expander(f"Chưa có email ({len(missing)})", expanded=False):
            if missing:
                data_table([{"Họ tên": r.display_name, "Tài khoản": r.username, "Vai trò": r.roles} for r in missing],
                           key=self.key("missing"))  # fmt: skip
            else:
                st.write("Mọi người dùng đã có email.")
        report_recipients_box(self, feature)  # UC-112 (2026-12-28)
