"""HR loads the two files of a pay period (UC-01, UC-02, UC-03)."""

import streamlit as st

from backend.core.base import EmptyRequest, UploadedFileDTO
from backend.core.gateway import gateway
from backend.features.attendance import AttendanceController
from backend.features.attendance.dto.import_dto import ImportFilesRequest, ImportFilesResponse
from frontend.core.base_page import BasePage
from frontend.core.components import data_table, files_upload, panel, section_title, show_success
from frontend.core.formatting import format_datetime, format_number

TYPES = (".xlsx", ".xls")


class AttendanceImportPage(BasePage):
    title = "Nhập dữ liệu"
    icon = "📥"
    slug = "import"
    description = (
        "Tải hai file HR tổng hợp mỗi kỳ. File chốt sau ghi đè file chốt trước, ngày nào đổi đều được ghi chú lại."
    )
    menu_group = "Quản lý"
    private = True

    def render(self) -> None:
        if (stored := self.state.pop("stored")) is not None:
            show_success(stored)
        version = self.state.get("version", 0)  # new, empty upload boxes after a save
        left, right = st.columns(2)
        with (
            left,
            panel("Chi tiết vào ra", description="File IN_OUT: mỗi dòng là giờ bấm vân tay một ngày của một người."),
        ):
            punches = files_upload("Kéo file IN_OUT vào đây", types=TYPES, key=self.key(f"punches.{version}"))
        with (
            right,
            panel("Bảng chấm công tổng hợp", description="File CHAM CONG: mỗi người một dòng, mỗi ngày một cột."),
        ):
            summaries = files_upload("Kéo file CHAM CONG vào đây", types=TYPES, key=self.key(f"summary.{version}"))
        files = [*punches, *summaries]
        if files:
            self._check_and_save(files, version)
        else:
            st.caption("Có thể kéo nhiều kỳ cùng lúc. Lỡ để file nhầm ô cũng không sao, ứng dụng tự nhận ra loại file.")
        self._history()

    def _check_and_save(self, files: list[UploadedFileDTO], version: int) -> None:
        attendance = gateway.open(AttendanceController)
        data_date = st.date_input(
            "Ngày HR chốt số liệu", value=None, format="DD/MM/YYYY", key=self.key(f"date.{version}"), width=320,
            help="Để trống: lấy ngày cuối cùng trong file. Khi hai file nói khác nhau về một ngày, file chốt sau được dùng; "
            "cùng ngày chốt thì file tải lên sau được dùng.",
        )  # fmt: skip
        request = ImportFilesRequest(files=files, data_date=data_date)
        mark = (data_date, tuple((f.filename, hash(f.content)) for f in files))  # another choice: check again
        if st.button("Kiểm tra file", icon=":material/fact_check:", key=self.key("check")):
            with st.spinner("Đang đọc file..."):
                self.state.set("preview", (mark, attendance.preview_import(request)))
        checked, preview = self.state.get("preview", (None, None))
        if checked != mark or preview is None:
            return
        self._preview(preview)
        if any(f.error for f in preview.files):
            st.caption("Bỏ file lỗi ra khỏi ô tải lên rồi kiểm tra lại.")
            return
        if st.button("Lưu vào hệ thống", type="primary", icon=":material/save:", key=self.key("save")):
            with st.spinner("Đang lưu..."):
                saved = attendance.commit_import(request)
            self.state.pop("preview")
            self.state.set("version", version + 1)
            changed, older = sum(f.changed_days for f in saved.files), sum(f.older_days for f in saved.files)
            self.state.set(
                "stored",
                f"Đã lưu {len(saved.files)} file. {format_number(changed)} ngày được điều chỉnh so với lần trước."
                + (f" {format_number(older)} ngày giữ nguyên vì đã có số liệu chốt sau." if older else ""),
            )
            st.rerun()

    @staticmethod
    def _preview(preview: ImportFilesResponse) -> None:
        for file in preview.files:
            if file.error:
                st.error(file.error, icon=":material/error:")
        good = [f for f in preview.files if not f.error]
        if not good:
            return
        for file in good:
            if file.older_days:
                st.warning(
                    f"{file.filename}: {format_number(file.older_days)} ngày sẽ không được áp dụng, vì số liệu đang lưu có "
                    f"ngày chốt sau {file.data_date:%d/%m/%Y}. Nếu file này mới hơn, hãy điền Ngày HR chốt số liệu.",
                    icon=":material/warning:",
                )
            if file.clashes:
                st.warning(
                    f"{file.filename} ghi khác một file khác vừa chọn ở {format_number(file.clashes)} ngày, mà hai file cùng "
                    "ngày cuối. Nếu đây là file lần 1 và lần 2, hãy lưu file lần 1 trước, rồi tải file lần 2 lên sau.",
                    icon=":material/warning:",
                )
        section_title("Các file này sẽ thay đổi gì")
        data_table([
            {
                "File": f.filename, "Loại": f.kind, "Kỳ lương": f.period,
                "Từ – đến": f"{f.first_day:%d/%m/%Y} – {f.last_day:%d/%m/%Y}" if f.first_day and f.last_day else "",
                "Ngày chốt": f"{f.data_date:%d/%m/%Y}" if f.data_date else "", "Nhân viên": f.employee_count,
                "Ngày mới": f.new_days, "Điều chỉnh": f.changed_days, "Không đổi": f.same_days,
                "Giữ bản mới hơn": f.older_days,
            }
            for f in good
        ])  # fmt: skip
        if not preview.changes:
            return
        shown = (
            f" ({format_number(len(preview.changes))} dòng đầu)" if preview.change_count > len(preview.changes) else ""
        )
        section_title(f"{format_number(preview.change_count)} ngày được điều chỉnh so với lần trước{shown}")
        data_table(
            [
                {"Ngày": f"{c.day:%d/%m/%Y}", "Mã NV": c.employee_code, "Họ tên": c.name, "Trước": c.before or "(trống)",
                 "Sau": c.after or "(trống)", "Ghi chú": c.note}
                for c in preview.changes
            ],
        )  # fmt: skip

    def _history(self) -> None:
        section_title("Đã tải lên")
        history = gateway.open(AttendanceController).list_imports(EmptyRequest()).items
        data_table(
            [
                {
                    "Tải lên lúc": format_datetime(h.uploaded_at), "Người tải": h.uploaded_by, "Loại": h.kind,
                    "Từ – đến": f"{h.first_day:%d/%m/%Y} – {h.last_day:%d/%m/%Y}", "Ngày chốt": f"{h.data_date:%d/%m/%Y}",
                    "Nhân viên": h.employee_count, "Ngày mới": h.new_days, "Điều chỉnh": h.changed_days, "File": h.filename,
                }
                for h in history
            ],
            empty_message="Chưa tải file nào.",
        )  # fmt: skip
