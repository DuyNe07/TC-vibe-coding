"""Extension 2026-12-28: recipients of the revenue report per department, checked before sending (UC-112, UC-113,
BR-226..BR-229): AC-305..AC-313."""

from io import BytesIO

import pytest
from openpyxl import load_workbook

from backend.core.base import EmptyRequest
from backend.core.exceptions import AppError
from backend.features.woven_costing.business.email_business import money
from backend.features.woven_costing.business.translation_business import TranslationBusiness
from backend.features.woven_costing.dto.email_dto import (
    ReportRecipientLineDTO,
    ResendEmailRequest,
    ResetReportRecipientsRequest,
    SaveMyEmailSettingsRequest,
    SaveReportRecipientsRequest,
)
from backend.features.woven_costing.dto.revenue_dto import RevenueReportRequest, RevenueReportResponse
from backend.features.woven_costing.models.email import EmailStatus, EmailType
from backend.features.woven_costing.models.enums import ReportDepartment, ReportStatus, ReportType
from backend.features.woven_costing.models.user_language import AppLanguage
from backend.features.woven_costing.repositories.revenue_report_repository import RevenueReportRepository
from backend.features.woven_costing.services.get_report_recipients_service import GetReportRecipientsService
from backend.features.woven_costing.services.list_report_recipients_service import ListReportRecipientsService
from backend.features.woven_costing.services.lock_revenue_report_service import LockRevenueReportService
from backend.features.woven_costing.services.recalculate_revenue_report_service import RecalculateRevenueReportService
from backend.features.woven_costing.services.resend_email_service import ResendEmailService
from backend.features.woven_costing.services.reset_report_recipients_service import ResetReportRecipientsService
from backend.features.woven_costing.services.save_my_email_settings_service import SaveMyEmailSettingsService
from backend.features.woven_costing.services.save_report_recipients_service import SaveReportRecipientsService
from backend.features.woven_costing.services.save_revenue_plan_service import SaveRevenuePlanService
from backend.features.woven_costing.services.save_revenue_report_service import SaveRevenueReportService
from backend.features.woven_costing.tests.helpers import HEAD, LEAD_FS1, SALES_FS1, SO, as_user, seed_master, user
from backend.features.woven_costing.tests.test_department_review_20261202 import TCDN, _oc
from backend.features.woven_costing.tests.test_email_20261203 import FakeMailer, account, logs, mail
from backend.features.woven_costing.tests.test_revenue_report_20261202 import WEAVER, _approved, _file

PLANT2 = user("tcdn2", "NGANH_NHUOM_TCDN")
MONTH = RevenueReportRequest(department=ReportDepartment.TCDN, month=11, year=2026)
OUTSIDE = "giamdoc@thanhcong.com.vn"


def _people(with_email: bool = True) -> None:
    seed_master()
    account(TCDN, with_email=with_email)
    for who in (PLANT2, HEAD, SO, WEAVER, LEAD_FS1):
        account(who)


def _set(to: list[str], cc: list[str] | None = None, **more: list[str]) -> str:
    with as_user(SO):
        return SaveReportRecipientsService().handle(SaveReportRecipientsRequest(
            department=ReportDepartment.TCDN, to_users=to, cc_users=cc or [], **more)).message  # fmt: skip


def _window(who=TCDN) -> list[ReportRecipientLineDTO]:  # type: ignore[no-untyped-def]
    with as_user(who):
        return GetReportRecipientsService().handle(MONTH).lines


def _ticked(who=TCDN) -> list[str]:  # type: ignore[no-untyped-def]
    return [x.key for x in _window(who) if x.checked]


def _save(mailer: FakeMailer, keys: list[str] | None, oc: str = "", who=TCDN) -> RevenueReportResponse:  # type: ignore[no-untyped-def]
    request = _file([[oc or _oc(51), "", 1000]]).model_copy(update={"recipients": keys})
    with as_user(who):
        return SaveRevenueReportService(mailer=mailer).handle(request)


def _lock(mailer: FakeMailer, keys: list[str] | None):  # type: ignore[no-untyped-def]
    with as_user(TCDN):
        return LockRevenueReportService(mailer=mailer).handle(MONTH.model_copy(update={"recipients": keys}))


def test_ac305_so_keeps_a_list_per_department_and_the_checks() -> None:
    _people()
    message = _set(["tcdn2", "HEAD"], ["so1", "head"], cc_addresses=[OUTSIDE.upper()])
    assert message == "Đã lưu người nhận báo cáo doanh thu ngành Nhuộm TCDN."
    with as_user(SO):
        row = next(r for r in ListReportRecipientsService().handle(EmptyRequest()).rows if r.configured)
    assert row.department == ReportDepartment.TCDN and row.updated_by_name
    assert (row.to_users, row.cc_users, row.cc_addresses) == (["tcdn2", "head"], ["so1"], [OUTSIDE])  # head: To wins
    with pytest.raises(AppError, match="Vui lòng chọn ít nhất 1 người nhận."):
        _set([], ["so1"])
    with pytest.raises(AppError, match='Email "sai-dia-chi" không đúng dạng'):
        _set(["head"], to_addresses=["sai-dia-chi"])
    with pytest.raises(AppError, match="Tối đa 100 người nhận"):
        _set(["head"], cc_addresses=[f"a{n}@abc.com" for n in range(100)])
    _set(["so1"])  # saved again: replaced, still one list
    with as_user(SO):
        assert [r.to_users for r in ListReportRecipientsService().handle(EmptyRequest()).rows if r.configured] == [
            ["so1"]
        ]


def test_ac306_by_role_until_a_list_is_kept_and_back_again() -> None:
    _people()
    by_role = {f"u:{x}" for x in ("tcdn2", "head", "so1")}
    first = _window()
    assert {x.key for x in first if x.checked} == by_role
    assert first[0].me and not first[0].checked and first[0].key == f"u:{TCDN.username}"
    _set(["head"])
    assert _ticked() == ["u:head"]
    with as_user(WEAVER):
        det = GetReportRecipientsService().handle(MONTH.model_copy(update={"department": ReportDepartment.WEAVING_HCM}))
    assert not det.configured and {x.key for x in det.lines if x.checked} == {"u:head", "u:so1"}
    with as_user(SO):
        done = ResetReportRecipientsService().handle(ResetReportRecipientsRequest(department=ReportDepartment.TCDN))
    assert done.message == "Báo cáo doanh thu ngành Nhuộm TCDN gửi theo vai trò."
    assert set(_ticked()) == by_role


def test_ac307_unticked_people_do_not_receive_this_time_only() -> None:
    _people()
    _approved(_oc(51))
    _set(["tcdn2", "head"], ["so1"], to_addresses=[OUTSIDE])
    assert _ticked() == ["u:tcdn2", "u:head", f"a:{OUTSIDE}", "u:so1"]
    mailer = FakeMailer()
    saved = _save(mailer, ["u:tcdn2", f"a:{OUTSIDE}", "u:so1"])
    assert mailer.sent[0].to == [mail("tcdn2"), OUTSIDE] and mailer.sent[0].cc == [mail("so1")]
    assert saved.email_note == "Đã gửi email cho 3 người."
    assert "u:head" in _ticked()


def test_ac308_only_me_or_no_mail_at_all() -> None:
    _people()
    _approved(_oc(51))
    mailer = FakeMailer()
    _save(mailer, [f"u:{TCDN.username}"])  # not in any list, still allowed
    assert [m.to for m in mailer.sent] == [[mail(TCDN.username)]] and mailer.sent[0].cc == []
    _set(["head"], [TCDN.username])  # in the list as CC: ticked, and alone he is the recipient
    assert _ticked() == [f"u:{TCDN.username}", "u:head"]
    _save(mailer, [f"u:{TCDN.username}"])
    assert mailer.sent[1].to == [mail(TCDN.username)] and mailer.sent[1].cc == []
    before = len(logs())
    saved = _save(mailer, [])
    assert saved.email_note == "Không gửi email." and saved.exists
    assert len(mailer.sent) == 2 and len(logs()) == before


def test_ac308_the_sender_without_address_can_not_choose_himself() -> None:
    _people(with_email=False)
    own = _window()[0]
    assert own.me and own.note == "chưa có email" and not own.checked


def test_ac309_nobody_outside_the_window_and_at_least_one_recipient() -> None:
    _people()
    _approved(_oc(51))
    _set(["tcdn2", "head"], ["so1"])
    with as_user(HEAD):
        SaveMyEmailSettingsService().handle(SaveMyEmailSettingsRequest(email=mail("head"), disabled=["E-12"]))
    head = next(x for x in _window() if x.key == "u:head")
    assert head.note == "đã tắt loại email này" and not head.checked
    mailer = FakeMailer()
    for keys in (["u:lead1"], ["a:la@abc.com"], ["u:head"]):
        with pytest.raises(AppError, match="Danh sách người nhận vừa thay đổi"):
            _save(mailer, keys)
    with pytest.raises(AppError, match="Vui lòng chọn ít nhất 1 người nhận, hoặc bấm nút không gửi email."):
        _save(mailer, ["u:so1"])  # only a CC left
    assert RevenueReportRepository().list_all() == [] and mailer.sent == []


def test_ac310_draft_recalculated_and_final_version() -> None:
    _people()
    _approved(_oc(51))
    mailer = FakeMailer()
    saved = _save(mailer, ["u:head"])
    title = "Báo cáo doanh thu ngành Nhuộm TCDN tháng 11/2026"
    assert mailer.sent[0].subject == f"[Tính giá vải dệt] BẢN NHÁP – {title}"
    assert "Đây là bản nháp, số liệu còn có thể thay đổi." in mailer.text(0)
    with as_user(TCDN):
        RecalculateRevenueReportService(mailer=mailer).handle(MONTH.model_copy(update={"recipients": ["u:so1"]}))
    assert mailer.sent[1].subject == f"[Tính giá vải dệt] BẢN NHÁP – {title} – cập nhật lần 2"
    assert mailer.sent[1].to == [mail("so1")]
    done = _lock(mailer, ["u:head", "u:so1"])
    assert done.message == "Đã chốt báo cáo doanh thu Nhuộm TCDN tháng 11/2026."
    assert done.email_note == "Đã gửi email cho 2 người."
    final = mailer.sent[2]
    assert final.subject == f"[Tính giá vải dệt] BẢN CHÍNH THỨC – {title}"
    assert (
        f"{TCDN.display_name} đã chốt báo cáo doanh thu ngành Nhuộm TCDN tháng 11/2026 (tỷ giá 24.200 đ/USD)."
        in mailer.text(2)
    )
    assert "bản nháp" not in mailer.text(2) and money(saved.totals.grand_total) in mailer.text(2)
    book = load_workbook(BytesIO(final.attachments[0].content))
    summary = {row[0]: row[1] for row in book["BCDT_SO"].iter_rows(min_row=2, values_only=True)}
    assert round(summary["Tổng doanh thu"]) == round(saved.totals.grand_total)


def test_ac310_a_failing_mailbox_never_undoes_the_lock_and_wrong_people_stop_it() -> None:
    _people()
    _approved(_oc(51))
    _save(FakeMailer(), [])
    with pytest.raises(AppError, match="Danh sách người nhận vừa thay đổi"):
        _lock(FakeMailer(), ["u:lead1"])
    report = RevenueReportRepository().of_month(ReportDepartment.TCDN, 11, 2026)
    assert report is not None and report.status == ReportStatus.DRAFT
    done = _lock(FakeMailer(failing="connection refused"), ["u:head"])
    assert done.email_warning.startswith("Đã lưu, nhưng chưa gửi được email")
    report = RevenueReportRepository().of_month(ReportDepartment.TCDN, 11, 2026)
    assert report is not None and report.status == ReportStatus.LOCKED
    assert logs(EmailType.REVENUE_REPORT)[0].status == EmailStatus.FAILED


def test_ac310_lock_without_mail() -> None:
    _people()
    _approved(_oc(51))
    mailer = FakeMailer()
    _save(mailer, [])
    assert (
        _lock(mailer, []).email_note == "Không gửi email."
        and mailer.sent == []
        and logs(EmailType.REVENUE_REPORT) == []
    )


def test_ac311_only_so_keeps_the_lists() -> None:
    _people()
    request = SaveReportRecipientsRequest(department=ReportDepartment.TCDN, to_users=["tcdn2"])
    for action in (lambda: SaveReportRecipientsService().handle(request),
                   lambda: ListReportRecipientsService().handle(EmptyRequest()),
                   lambda: ResetReportRecipientsService().handle(
                       ResetReportRecipientsRequest(department=ReportDepartment.TCDN))):  # fmt: skip
        with (
            as_user(TCDN),
            pytest.raises(AppError, match="Chỉ Phòng SO được sửa danh sách người nhận báo cáo doanh thu."),
        ):
            action()
    with as_user(WEAVER), pytest.raises(AppError, match="Bạn không có quyền xem báo cáo của ngành"):
        GetReportRecipientsService().handle(MONTH)
    with as_user(SALES_FS1), pytest.raises(AppError):
        GetReportRecipientsService().handle(MONTH)
    with as_user(SO):
        for department in ReportDepartment:
            SaveReportRecipientsService().handle(SaveReportRecipientsRequest(department=department, to_users=["so1"]))


def test_ac312_sent_again_to_the_people_of_that_time() -> None:
    _people()
    _approved(_oc(51))
    _set(["tcdn2", "head"], ["so1"], to_addresses=[OUTSIDE])
    mailer = FakeMailer()
    _save(mailer, [f"u:{TCDN.username}"])
    with as_user(SO):
        ResendEmailService(mailer=mailer).handle(ResendEmailRequest(log_id=logs()[0].id))
    assert mailer.sent[1].to == [mail(TCDN.username)] and mailer.sent[1].subject.endswith("(gửi lại)")
    _save(mailer, ["u:head", f"a:{OUTSIDE}", "u:so1"])
    with as_user(SO):
        ResendEmailService(mailer=mailer).handle(ResendEmailRequest(log_id=logs()[0].id))
    assert mailer.sent[3].to == [mail("head"), OUTSIDE] and mailer.sent[3].cc == [mail("so1")]


def test_ac313_a_plan_sends_nothing_and_the_rate_of_the_year_stays() -> None:
    _people()
    _approved(_oc(51))
    mailer = FakeMailer()
    plan = _file([[_oc(51), "", 1000]]).model_copy(update={"report_type": ReportType.PLAN})
    with as_user(TCDN):
        SaveRevenuePlanService().handle(plan)
    assert logs(EmailType.REVENUE_REPORT) == []
    _save(mailer, ["u:head"])
    assert "tỷ giá 24.200 đ/USD" in mailer.text()


def test_two_accounts_with_one_address_are_one_line() -> None:
    _people()
    from backend.features.woven_costing.dto.email_dto import SaveRecipientEmailRequest
    from backend.features.woven_costing.services.save_recipient_email_service import SaveRecipientEmailService

    with as_user(SO):
        SaveRecipientEmailService().handle(SaveRecipientEmailRequest(username="tcdn2", email=mail("head")))
    _set(["tcdn2", "head"], to_addresses=[mail("head"), mail(TCDN.username)])
    lines = _window()
    assert [x.email for x in lines] == [mail(TCDN.username), mail("head")]
    assert lines[0].me and lines[0].checked  # his address is in the list


def test_new_texts_have_an_english_version() -> None:
    english = TranslationBusiness(AppLanguage.EN)
    for text in ("Đã lưu người nhận báo cáo doanh thu ngành Nhuộm TCDN.", "Sẽ gửi cho 3 người.", "Chỉ gửi cho tôi",
                 "Lưu báo cáo tháng 12/2026. Email sẽ gửi cho:", "Chốt, không gửi email", "Người A (tôi)",
                 "Đã chốt báo cáo doanh thu Nhuộm TCDN tháng 11/2026. Không gửi email.",
                 "Chỉ Phòng SO được sửa danh sách người nhận báo cáo doanh thu."):  # fmt: skip
        assert english.text(text) != text, text
