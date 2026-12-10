"""Screen 17 - Lịch sử email (extension 2026-12-03, UC-95, UC-96, BR-157, BR-158): every e-mail the app sent or tried,
the last 7 days by default; rows that could not be sent are marked red (🔴); "Gửi lại" after a confirmation."""

from datetime import date, timedelta

from backend.core.gateway import gateway
from backend.features.woven_costing import WovenCostingController
from backend.features.woven_costing.dto.email_dto import EmailLogRequest, EmailLogRowDTO, ResendEmailRequest
from frontend.features.woven_costing.components.dialogs import confirm_dialog
from frontend.features.woven_costing.components.errors import attempt
from frontend.features.woven_costing.components.flash import show_flash, with_mail
from frontend.features.woven_costing.components.i18n import data_table, st, stat_row
from frontend.features.woven_costing.components.numbers import local_dt
from frontend.features.woven_costing.components.woven_page import WovenPage

ALL = "Tất cả"
STATUSES = ("Đã gửi", "Không gửi được", "Không có người nhận")
MARKS = {"Đã gửi": "🟢 Đã gửi", "Không gửi được": "🔴 Không gửi được", "Không có người nhận": "⚪ Không có người nhận"}


def _row(r: EmailLogRowDTO) -> dict[str, object]:
    return {"id": r.id, "Thời gian": local_dt(r.sent_at), "Loại": r.type_label, "Tiêu đề": r.subject, "Người nhận": r.recipients,
            "Phiếu / số": r.document, "File": r.attachment, "Trạng thái": MARKS.get(r.status, r.status),
            "Lý do": r.error, "Bỏ qua": r.skipped, "Người gửi": r.sent_by_name, "Gửi từ": r.sent_from,
            "Gửi lại": "Có" if r.resent else ""}  # fmt: skip


class EmailLogPage(WovenPage):
    title = "Lịch sử email · Email log"
    icon = "🗂️"
    slug = "lich-su-email"
    menu_group = "Phòng SO · SO department"
    description = "Các email ứng dụng đã gửi hoặc chưa gửi được, kèm lý do; gửi lại email chưa gửi được."

    def render(self) -> None:
        show_flash(self.state)
        feature = gateway.open(WovenCostingController)
        c1, c2, c3, c4, c5 = st.columns([1, 1, 1.4, 1.2, 1.4])
        start = c1.date_input("Từ ngày", value=date.today() - timedelta(days=7), format="DD/MM/YYYY",
                              key=self.key("from"))  # fmt: skip
        end = c2.date_input("Đến ngày", value=date.today(), format="DD/MM/YYYY", key=self.key("to"))
        data = attempt(lambda: feature.list_email_log(EmailLogRequest(date_from=start, date_to=end)))
        if data is None:
            return
        types = {t.label: t.code for t in data.type_options}
        kind = c3.selectbox("Loại email", [ALL, *types], key=self.key("kind"))
        status = c4.selectbox("Trạng thái", [ALL, *STATUSES], key=self.key("status"))
        text = c5.text_input("Tìm (tiêu đề, người nhận, số phiếu)", key=self.key("text"))
        rows = [r for r in data.rows if (kind == ALL or r.email_type == types[kind])
                and (status == ALL or r.status == status)
                and (not text or text.lower() in f"{r.subject} {r.recipients} {r.document}".lower())]  # fmt: skip
        stat_row([(s, sum(1 for r in rows if r.status == s)) for s in STATUSES])
        failed = sum(1 for r in rows if r.status == "Không gửi được")
        if failed:
            st.error(f"{failed} email chưa gửi được (dòng 🔴). Chọn dòng để xem lý do và gửi lại.", icon="📮")
        picked = data_table(
            [_row(r) for r in rows], selection="single", key=self.key("grid"),
            column_order=["Thời gian", "Loại", "Tiêu đề", "Người nhận", "Phiếu / số", "File", "Trạng thái", "Lý do",
                          "Bỏ qua", "Người gửi", "Gửi từ", "Gửi lại"],
            column_config={"Thời gian": st.column_config.DatetimeColumn(format="DD/MM/YYYY HH:mm")},
            empty_message="Không có email trong khoảng ngày này.",
        )  # fmt: skip
        one = next((r for r in rows if picked and r.id == picked[0]["id"]), None)
        if one is None:
            return
        if one.message:
            st.info(f"Lời nhắn: {one.message}", icon="✉️")
        if st.button("Gửi lại", icon=":material/forward_to_inbox:", key=self.key("resend"), disabled=not one.can_resend,
                     help=None if one.can_resend else "Chỉ Phòng SO, hoặc người đã tự gửi email này, được gửi lại."):  # fmt: skip
            confirm_dialog(
                self.state, self.key("resend_dialog"), "Gửi lại email",
                f"Gửi lại email \"{one.subject}\"? Người nhận được tính lại theo email hiện có.", "Gửi lại",
                lambda _: with_mail(feature.resend_email(ResendEmailRequest(log_id=one.id))),
            )  # fmt: skip
