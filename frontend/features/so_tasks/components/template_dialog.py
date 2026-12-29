"""Screen 4: the window "Mẫu email" (BR-59)."""

import streamlit as st

from backend.features.so_tasks import SoTasksController
from backend.features.so_tasks.dto.common_dto import FormOptionsDTO
from backend.features.so_tasks.dto.email_dto import AUTO_FIELDS, EmailTemplateDTO, EmailTemplateInputDTO
from backend.features.so_tasks.dto.recurring_dto import SaveRecurringRequest
from frontend.features.so_tasks.components.dialog_state import Window
from frontend.features.so_tasks.components.display import date_text, md_escape
from frontend.features.so_tasks.components.feedback import finish, guarded
from frontend.features.so_tasks.components.mail_parts import SUBJECT_MAX, mail_preview, parts_editor

NEW = "Tạo mẫu mới"


@st.dialog("Mẫu email", width="large", icon=":material/mail:")
def template_window(window: Window, feature: SoTasksController, options: FormOptionsDTO) -> None:
    templates: dict[str, EmailTemplateDTO] = {t.id: t for t in window.data["templates"]}
    chosen = st.selectbox(
        "Mẫu",
        ["", *templates],
        index=1 if templates else 0,
        format_func=lambda i: _name(templates[i]) if i else NEW,
        key=window.key("template"),
    )
    template = templates.get(chosen)
    if template is not None:
        used = f"đang dùng ở {template.used_by} việc định kỳ" if template.used_by else "chưa dùng ở việc định kỳ nào"
        st.caption(f"Người tạo: {md_escape(template.created_by_name)} · {used}")
    if template is None or template.can_edit:
        _form(window, feature, template)
    else:
        st.caption("Bạn chỉ xem được mẫu này. Hãy nhờ người tạo, sếp hoặc trưởng team sửa.")
    if template is not None:
        st.markdown(f"**Xem trước cho ngày {date_text(template.preview_day)}**")
        mail_preview(template.preview, key=window.key(f"preview.{template.id}"))


def _name(template: EmailTemplateDTO) -> str:
    return template.name if template.is_active else f"{template.name} (ngừng dùng)"


def _form(window: Window, feature: SoTasksController, template: EmailTemplateDTO | None) -> None:
    ident = template.id if template else "new"

    def key(name: str) -> str:
        return window.key(f"{name}.{ident}")

    name = st.text_input("Tên mẫu", template.name if template else "", max_chars=100, key=key("name"))
    people = "Cách nhau bằng dấu chấm phẩy, hoặc chép từ ô người nhận của Outlook"
    to = st.text_area(
        "Người nhận", "; ".join(template.to) if template else "", height=68, placeholder=people, key=key("to")
    )
    cc = st.text_area("Cc", "; ".join(template.cc) if template else "", height=68, key=key("cc"))
    subject = st.text_input(
        "Tiêu đề email", template.subject if template else "", max_chars=SUBJECT_MAX, key=key("subject")
    )
    with st.expander("Các ô tự điền"):
        st.caption("Chép vào tiêu đề hoặc nội dung, ứng dụng điền ngày đúng cho từng kỳ:")
        st.code("\n".join(f"[{name}]" for name in AUTO_FIELDS), language=None)
        st.caption(
            "Chữ khác trong ngoặc vuông, ví dụ \\[tổng doanh thu\\], là ô người làm điền mỗi kỳ. "
            "Chữ viết hoa toàn bộ trong ngoặc vuông được giữ nguyên."
        )
    parts = parts_editor(window, f"parts.{ident}", template.parts if template else [], addresses=True)
    reply_days = st.number_input(
        "Hạn phản hồi là ngày làm việc thứ mấy sau ngày gửi",
        min_value=1,
        max_value=20,
        value=template.reply_days if template else 1,
        step=1,
        key=key("reply"),
    )
    is_active = st.toggle("Còn dùng", template.is_active if template else True, key=key("active"))
    if not st.button("Lưu mẫu email", type="primary", key=key("save")):
        return
    typed = EmailTemplateInputDTO(
        id=template.id if template else None,
        data_stamp=template.data_stamp if template else "",
        name=name,
        to=to,
        cc=cc,
        subject=subject,
        parts=parts,
        reply_days=reply_days,
        is_active=is_active,
    )
    result = guarded(lambda: feature.save_recurring(SaveRecurringRequest(template=typed)))
    if result is not None:
        finish(window.page, result.message)
