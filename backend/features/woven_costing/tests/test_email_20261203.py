"""Extension 2026-12-03 "email" (UC-90..UC-96, BR-148..BR-158): AC-162..AC-173. A fake mailer records what would be
sent (no network); accounts are the /admin users with roles of the app."""

from datetime import date, datetime, timedelta, timezone
from decimal import Decimal

import pytest

from backend.core.access import User, UserRepository
from backend.core.current_user import CurrentUser
from backend.core.exceptions import AppError, MailError
from backend.core.jobs import APP_RUNNER, JobStore, Scheduler, jobs_of
from backend.core.mail import MailMessage
from backend.core.mail.message import text_with_footer
from backend.features.woven_costing.business.email_business import EmailBusiness
from backend.features.woven_costing.controllers.woven_costing_controller import WovenCostingController
from backend.features.woven_costing.dto.costsheet_dto import CostsheetActionRequest
from backend.features.woven_costing.dto.department_dto import (
    CreateRequestItemDTO,
    CreateRequestsRequest,
    ReviewActionRequest,
    ReviewTargetDTO,
)
from backend.features.woven_costing.dto.dyeing_job_dto import CreateDyeingJobRequest, DyeingJobActionRequest
from backend.features.woven_costing.dto.email_dto import (
    EmailLogRequest,
    ResendEmailRequest,
    SaveMyEmailSettingsRequest,
    SaveRecipientEmailRequest,
    SendManualEmailRequest,
)
from backend.features.woven_costing.dto.list_dto import BulkApproveRequest
from backend.features.woven_costing.dto.quote_dto import (
    CreateQuoteRequestRequest,
    QuoteTarget,
    RequestAction,
    ReviewAction,
    ReviewQuotesRequest,
    SalesQuoteRequest,
    SubmitQuotesRequest,
    UpdateQuoteRequestRequest,
)
from backend.features.woven_costing.models.email import EmailStatus, EmailType
from backend.features.woven_costing.models.enums import (
    CostsheetStatus,
    Department,
    DyePlant,
    QuoteKind,
    QuoteRequestStatus,
    QuoteStatus,
    RequestKind,
    ReviewDocType,
)
from backend.features.woven_costing.models.master import Holiday
from backend.features.woven_costing.repositories.costsheet_repository import CostsheetRepository
from backend.features.woven_costing.repositories.email_repository import EmailLogRepository
from backend.features.woven_costing.repositories.master_repository import HolidayRepository
from backend.features.woven_costing.repositories.quote_repository import ChemicalQuoteRepository, QuoteRequestRepository
from backend.features.woven_costing.services.approve_costsheet_service import ApproveCostsheetService
from backend.features.woven_costing.services.approve_dyeing_jobs_service import ApproveDyeingJobsService
from backend.features.woven_costing.services.create_costsheet_service import CreateCostsheetService
from backend.features.woven_costing.services.create_dyeing_job_service import CreateDyeingJobService
from backend.features.woven_costing.services.create_quote_request_service import CreateQuoteRequestService
from backend.features.woven_costing.services.create_sales_requests_service import CreateSalesRequestsService
from backend.features.woven_costing.services.get_my_email_settings_service import GetMyEmailSettingsService
from backend.features.woven_costing.services.list_email_log_service import ListEmailLogService
from backend.features.woven_costing.services.list_my_tasks_service import ListMyTasksService
from backend.features.woven_costing.services.list_recipient_emails_service import ListRecipientEmailsService
from backend.features.woven_costing.services.new_version_service import NewVersionService
from backend.features.woven_costing.services.resend_email_service import ResendEmailService
from backend.features.woven_costing.services.return_costsheet_service import ReturnCostsheetService
from backend.features.woven_costing.services.review_document_service import ReviewDocumentService
from backend.features.woven_costing.services.review_quotes_service import ReviewQuotesService
from backend.features.woven_costing.services.save_chemical_prices_service import SaveChemicalPricesService
from backend.features.woven_costing.services.save_draft_service import SaveDraftService
from backend.features.woven_costing.services.save_dyeing_job_service import SaveDyeingJobService
from backend.features.woven_costing.services.save_my_email_settings_service import SaveMyEmailSettingsService
from backend.features.woven_costing.services.save_recipient_email_service import SaveRecipientEmailService
from backend.features.woven_costing.services.save_revenue_report_service import SaveRevenueReportService
from backend.features.woven_costing.services.send_manual_email_service import SendManualEmailService
from backend.features.woven_costing.services.send_morning_tasks_service import SendMorningTasksService
from backend.features.woven_costing.services.submit_costsheet_service import SubmitCostsheetService
from backend.features.woven_costing.services.submit_dyeing_job_service import SubmitDyeingJobService
from backend.features.woven_costing.services.submit_quotes_service import SubmitQuotesService
from backend.features.woven_costing.services.update_quote_request_service import UpdateQuoteRequestService
from backend.features.woven_costing.tests.helpers import (
    HEAD,
    LEAD_FS1,
    LEAD_FS2,
    SALES_FS1,
    SALES_FS2,
    SO,
    TODAY,
    as_user,
    create_request,
    full_input,
    seed_master,
    user,
)
from backend.features.woven_costing.tests.test_department_review_20261202 import TCDN, _oc, _sheet
from backend.features.woven_costing.tests.test_dyeing_job_20261125 import _typed
from backend.features.woven_costing.tests.test_quotes_20261203 import (
    PLANT_HEAD,
    PROCESS_QUOTER,
    QUOTER,
    _seed_quotes,
)
from backend.features.woven_costing.tests.test_revenue_report_20261202 import WEAVER, _approved, _file

D = Decimal
VN = timezone(timedelta(hours=7))
QUOTER2 = user("hc2", "TCDN_BAO_GIA_HC")


class FakeMailer:
    """Records the messages; ``failing`` = the reason the framework would give."""

    def __init__(self, failing: str = "") -> None:
        self.sent: list[MailMessage] = []
        self.failing = failing

    def send(self, message: MailMessage) -> None:
        if self.failing:
            raise MailError(self.failing)
        self.sent.append(message)

    def text(self, index: int = -1) -> str:
        return text_with_footer(self.sent[index].content, "http://app")


def mail(name: str) -> str:
    return f"{name}@thanhcong.com.vn"


def account(current: CurrentUser, with_email: bool = True) -> None:
    """The user on /admin (roles = his permissions) and, when asked, his address (4.36)."""
    UserRepository().add(User(username=current.username, full_name=current.full_name,
                              permissions=sorted(current.permissions)))  # fmt: skip
    if with_email:
        with as_user(None):
            SaveRecipientEmailService().handle(SaveRecipientEmailRequest(username=current.username,
                                                                         email=mail(current.username)))  # fmt: skip


def logs(kind: EmailType | None = None) -> list:  # type: ignore[type-arg]
    rows = EmailLogRepository().newest_first()
    return [r for r in rows if kind is None or r.email_type == kind]


def _submitted(mailer: FakeMailer, sell: Decimal | None = None):  # type: ignore[no-untyped-def]
    with as_user(SALES_FS1):
        created = CreateCostsheetService(today=TODAY).handle(create_request())
        SaveDraftService(today=TODAY).handle(full_input(created, sell) if sell else full_input(created))
        return SubmitCostsheetService(today=TODAY, mailer=mailer).handle(
            CostsheetActionRequest(costsheet_id=created.id)
        )


def test_ac162_costsheet_waiting_returned_and_no_mail_when_approved_automatically() -> None:
    """AC-162 (BR-148 E-01 / E-02, BR-149, BR-151)."""
    seed_master()
    for who in (SALES_FS1, LEAD_FS1, LEAD_FS2, HEAD, SO):
        account(who)
    mailer = FakeMailer()
    sent = _submitted(mailer)
    assert sent.status == CostsheetStatus.CHO_DUYET and sent.email_note == "Đã gửi email cho 2 người."
    first = mailer.sent[0]
    assert sorted(first.to) == [mail("head"), mail("lead1")], "team FS1 leader + head; not Sales, FS2 or SO"
    # BR-180 (2026-12-09): "<English> / <Tiếng Việt>"
    assert first.subject == (f"[Tính giá vải dệt] Costsheet {sent.costsheet_no} v1 pending approval / "
                             f"Costsheet {sent.costsheet_no} v1 chờ duyệt")  # fmt: skip
    body = mailer.text(0)
    for fact in (sent.costsheet_no, "EM35790026", "Ichimura Sangyo", "GP%", "Kính gửi anh/chị,"):
        assert fact in body
    assert f"costsheet?costsheet={sent.id}" in body
    with as_user(LEAD_FS1):
        back = ReturnCostsheetService(mailer=mailer).handle(
            CostsheetActionRequest(costsheet_id=sent.id, reason="Sai giá sợi"))  # fmt: skip
    assert back.message.startswith("Đã trả lại costsheet") and back.email_note == "Đã gửi email cho 1 người."
    assert mailer.sent[-1].to == [mail("sales1")] and "bị trả lại" in mailer.sent[-1].subject
    assert "Lý do trả lại: Sai giá sợi" in mailer.text() and "Kính gửi anh/chị Sales1," in mailer.text()
    with as_user(SALES_FS1):
        again = SubmitCostsheetService(today=TODAY, mailer=mailer).handle(CostsheetActionRequest(costsheet_id=sent.id))
    with as_user(LEAD_FS1):
        approved = ApproveCostsheetService(mailer=mailer).handle(CostsheetActionRequest(costsheet_id=again.id))
    assert "đã được duyệt" in mailer.sent[-1].subject
    count = len(mailer.sent)
    with as_user(SALES_FS1):
        v2 = NewVersionService(today=TODAY).handle(CostsheetActionRequest(costsheet_id=approved.id))
        SaveDraftService(today=TODAY).handle(full_input(v2, note="Chỉ đổi ghi chú"))
        auto = SubmitCostsheetService(today=TODAY, mailer=mailer).handle(CostsheetActionRequest(costsheet_id=v2.id))
    assert auto.auto_approved and len(mailer.sent) == count and auto.email_note == ""
    assert [r.status for r in logs(EmailType.COSTSHEET_WAITING)] == [EmailStatus.SENT, EmailStatus.SENT]


def test_ac163_dyeing_job_waiting_and_one_mail_per_order_when_approving_many() -> None:
    """AC-163 (E-03, E-04, UC-48)."""
    seed_master()
    for who in (SALES_FS1, LEAD_FS1, HEAD):
        account(who)
    mailer = FakeMailer()
    ids = []
    with as_user(SALES_FS1):
        for _ in range(2):
            created = CreateDyeingJobService(today=TODAY).handle(
                CreateDyeingJobRequest(customer_name="Ichimura Sangyo")
            )
            SaveDyeingJobService().handle(_typed(created))
            SubmitDyeingJobService(mailer=mailer).handle(DyeingJobActionRequest(job_id=created.id))
            ids.append(created.id)
    assert len(mailer.sent) == 2 and "chờ duyệt" in mailer.sent[0].subject
    assert sorted(mailer.sent[0].to) == [mail("head"), mail("lead1")]
    with as_user(LEAD_FS1):
        result = ApproveDyeingJobsService(mailer=mailer).handle(BulkApproveRequest(ids=ids))
    assert result.message == "Đã duyệt 2 phiếu gia công." and result.email_note == "Đã gửi email cho 2 người."
    decided = mailer.sent[2:]
    assert len(decided) == 2 and all(m.to == [mail("sales1")] and "đã được duyệt" in m.subject for m in decided)


def test_ac164_department_reject_sends_only_e05_and_sales_request_e06() -> None:
    """AC-164 (E-05, E-06, BR-115 sửa)."""
    seed_master()
    for who in (SALES_FS1, LEAD_FS1, HEAD, TCDN):
        account(who)
    waiting = _sheet(_oc(91))
    mailer = FakeMailer()
    target = ReviewTargetDTO(doc_type=ReviewDocType.COSTSHEET, doc_id=waiting.id, reason="Thiếu công đoạn Soaping")
    with as_user(TCDN):
        done = ReviewDocumentService(mailer=mailer).handle(
            ReviewActionRequest(department=Department.TCDN, target=target, approve=False))  # fmt: skip
    assert done.message.endswith("Sales đã nhận lý do.") and len(mailer.sent) == 1
    assert mailer.sent[0].to == [mail("sales1")] and "Ngành Nhuộm TCDN từ chối" in mailer.sent[0].subject
    assert "Thiếu công đoạn Soaping" in mailer.text() and logs(EmailType.COSTSHEET_DECIDED) == []
    stored = CostsheetRepository().get(waiting.id)
    assert stored is not None and stored.status == CostsheetStatus.TRA_LAI
    item = CreateRequestItemDTO(kind=RequestKind.PRICE_OC, oc_no=_oc(92), buyer="Ichimura Sangyo",
                                sales_username="sales1", note="Đang sản xuất")  # fmt: skip
    with as_user(TCDN):
        sent = CreateSalesRequestsService(today=TODAY, mailer=mailer).handle(
            CreateRequestsRequest(department=Department.TCDN, items=[item]))  # fmt: skip
    assert sent.message == "Đã gửi yêu cầu YC-TCDN-2026-00001 cho Sales1."
    assert mailer.sent[-1].to == [mail("sales1")] and "YC-TCDN-2026-00001" in mailer.sent[-1].subject
    with as_user(SALES_FS1):
        rows = next(g for g in ListMyTasksService(today=TODAY).handle(None).groups if g.code == "dept_requests").rows
    assert any(r.oc_no == _oc(92) for r in rows)


def _quote_request(mailer: FakeMailer) -> str:
    with as_user(SALES_FS1):
        created = CreateCostsheetService(today=TODAY).handle(create_request(dye_plant=DyePlant.TCDN))
        SaveDraftService(today=TODAY).handle(full_input(created))
        CreateQuoteRequestService(mailer=mailer).handle(CreateQuoteRequestRequest(
            doc_id=created.id, target="Coating", target_index=0, quote_kind=QuoteKind.COATING, tcfno="EM35790026",
            sy_item="SN04", customer_name="Ichimura Sangyo"))  # fmt: skip
    return created.id


def test_ac165_quote_request_to_chemical_quoters_and_answer_to_sales() -> None:
    """AC-165 (E-07, E-08)."""
    _seed_quotes()
    for who in (SALES_FS1, QUOTER, QUOTER2, PROCESS_QUOTER):
        account(who)
    mailer = FakeMailer()
    _quote_request(mailer)
    assert sorted(mailer.sent[0].to) == [mail("hc1"), mail("hc2")], "the process quoter gets nothing"
    request = QuoteRequestRepository().list_all()[0]
    existing = ChemicalQuoteRepository().list_all()
    code = next(q.quote_code for q in existing if q.status == QuoteStatus.APPROVED) if existing else ""
    if not code:
        from backend.features.woven_costing.services.import_quote_file_service import ImportQuoteFileService
        from backend.features.woven_costing.tests.test_quotes_20261203 import _coating_file

        with as_user(QUOTER):
            ImportQuoteFileService().handle(_coating_file())
        code = "CT-390"
    with as_user(QUOTER):
        answered = UpdateQuoteRequestService(mailer=mailer).handle(UpdateQuoteRequestRequest(
            request_id=request.id, action=RequestAction.USE_EXISTING, code=code))  # fmt: skip
    assert answered.email_note == "Đã gửi email cho 1 người."
    assert mailer.sent[-1].to == [mail("sales1")] and "đã có giá" in mailer.sent[-1].subject
    assert code in mailer.text()
    assert QuoteRequestRepository().list_all()[0].status == QuoteRequestStatus.DONE


def test_ac166_quotes_waiting_one_mail_and_decided_one_mail_per_creator() -> None:
    """AC-166 (E-09, E-10)."""
    _seed_quotes()
    for who in (QUOTER, QUOTER2, PLANT_HEAD, SO):
        account(who)
    from backend.features.woven_costing.dto.quote_dto import (
        ChemicalQuoteInputDTO,
        ChemicalQuoteRequest,
        QuoteLayerDTO,
        RecipeLineDTO,
    )
    from backend.features.woven_costing.services.save_chemical_quote_service import SaveChemicalQuoteService
    from backend.features.woven_costing.tests.test_quotes_20261203 import CT390

    layers = [QuoteLayerDTO(glue_gy=layer.glue_gy, lines=[RecipeLineDTO(chemical=ln.chemical, amount=ln.amount)
                                                          for ln in layer.lines]) for layer in CT390]  # fmt: skip

    def draft(who: CurrentUser, sy: str) -> str:
        with as_user(who):
            saved = SaveChemicalQuoteService().handle(ChemicalQuoteRequest(quote=ChemicalQuoteInputDTO(
                kind=QuoteKind.COATING, sy_item=sy, treatment="PU", layers=layers)))  # fmt: skip
        return saved.quote.id

    mailer = FakeMailer()
    mine = [draft(QUOTER, f"SY{n}") for n in range(3)]
    with as_user(QUOTER):
        SubmitQuotesService(mailer=mailer).handle(SubmitQuotesRequest(target=QuoteTarget.CHEMICAL, quote_ids=mine))
    assert (
        len(mailer.sent) == 1 and mailer.sent[0].to == [mail("tn1")] and "3 báo giá chờ duyệt" in mailer.sent[0].subject
    )
    other = draft(QUOTER2, "SY9")
    with as_user(QUOTER2):
        SubmitQuotesService(mailer=mailer).handle(SubmitQuotesRequest(target=QuoteTarget.CHEMICAL, quote_ids=[other]))
    with as_user(PLANT_HEAD):
        ReviewQuotesService(mailer=mailer).handle(ReviewQuotesRequest(
            target=QuoteTarget.CHEMICAL, action=ReviewAction.APPROVE, quote_ids=[mine[0], other]))  # fmt: skip
    decided = mailer.sent[2:]
    assert sorted(m.to[0] for m in decided) == [mail("hc1"), mail("hc2")]


def test_ac167_new_price_list_mail_counts_quotes_that_change() -> None:
    """AC-167 (E-11)."""
    _seed_quotes()
    for who in (QUOTER, PROCESS_QUOTER, PLANT_HEAD, SO):
        account(who)
    from backend.features.woven_costing.dto.quote_dto import PriceFileRequest
    from backend.features.woven_costing.tests.helpers import xlsx

    head = [["Bảng giá hóa chất"], [None, None, None, 25594],
            ["Material Name", "Name Simply", "Unit in ERP", "Unit price by VND", "Unit", "Suppliers", "Month"],
            ["CHELA 200", "CHELA 200", 66720, 66720, "KG", "SAMJIN", 10]]  # fmt: skip
    request = PriceFileRequest(file=xlsx([], "gia.xlsx", sheets={"Don gia HC": head}), effective_from=date(2026, 12, 1),
                               exchange_rate=D(25594))  # fmt: skip
    mailer = FakeMailer()
    with as_user(SO):
        saved = SaveChemicalPricesService(mailer=mailer).handle(request)
    assert saved.email_note == "Đã gửi email cho 2 người."
    assert sorted(mailer.sent[0].to) == [mail("hc1"), mail("tn1")]
    assert "Báo giá đã duyệt sẽ đổi giá nếu tính lại" in mailer.text()


def test_ac168_revenue_report_mail_on_save_only_with_the_file() -> None:
    """AC-168 (BR-155)."""
    seed_master()
    for who in (TCDN, HEAD, SO, WEAVER, LEAD_FS1):
        account(who)
    _approved(_oc(51))
    mailer = FakeMailer()
    with as_user(TCDN):
        first = SaveRevenueReportService(mailer=mailer).handle(_file([[_oc(51), "", 1000]]))
        SaveRevenueReportService(mailer=mailer).handle(_file([[_oc(51), "", 1200]]))
    assert first.email_note == "Đã gửi email cho 2 người."
    assert sorted(mailer.sent[0].to) == [mail("head"), mail("so1")], "TCDN (the saver), head, SO; not weaving"
    assert mailer.sent[0].subject == "[Tính giá vải dệt] Báo cáo doanh thu ngành Nhuộm TCDN tháng 11/2026"
    assert mailer.sent[1].subject.endswith("– cập nhật lần 2")
    assert mailer.sent[0].attachments[0].filename.endswith(".xlsx") and "Tổng doanh thu" in mailer.text(0)


def test_ac169_morning_mail_working_days_once_a_day() -> None:
    """AC-169 (BR-154): Monday 01/12/2026, Saturday and a holiday; the job runs once per day."""
    seed_master()
    for who in (SALES_FS1, LEAD_FS1, LEAD_FS2):
        account(who)
    for _ in range(3):
        _submitted(FakeMailer())
    mailer = FakeMailer()
    monday = date(2026, 12, 1)
    result = SendMorningTasksService(today=monday, mailer=mailer).handle(None)
    assert result.message == "Đã gửi 1 email Việc chờ tôi." and mailer.sent[0].to == [mail("lead1")]
    assert mailer.sent[0].subject == "[Tính giá vải dệt] Việc chờ bạn ngày 01/12/2026: 3 việc"
    with as_user(LEAD_FS1):
        groups = ListMyTasksService(today=monday).handle(None).groups
    assert sum(len(g.rows) for g in groups) == 3, "same count as Screen 3"
    saturday = SendMorningTasksService(today=date(2026, 12, 5), mailer=mailer).handle(None)
    HolidayRepository().add(Holiday(date=date(2026, 12, 2), name="Nghỉ bù"))
    holiday = SendMorningTasksService(today=date(2026, 12, 2), mailer=mailer).handle(None)
    assert len(mailer.sent) == 1 and "ngày nghỉ" in saturday.message and "ngày nghỉ" in holiday.message
    job = next(j for j in jobs_of(WovenCostingController) if j.action == "send_morning_tasks")
    assert job.schedule.weekdays == (0, 1, 2, 3, 4) and job.schedule.describe().endswith("07:30")
    store = JobStore()
    with as_user(CurrentUser("admin", is_admin=True)):
        store.switch_app_job(job, True)
    switch = store.switch_of(job, APP_RUNNER)
    store.switches.save(switch.model_copy(update={"created_at": datetime(2026, 11, 30, tzinfo=VN)}))
    scheduler = Scheduler((job,), store)
    at = datetime(2026, 12, 7, 7, 30, tzinfo=VN)  # a Monday
    assert len(scheduler.tick(at)) == 1 and scheduler.tick(at + timedelta(minutes=5)) == []
    assert len(logs(EmailType.MORNING_TASKS)) == 2, "1 by the test above + 1 by the job (not twice)"


def test_ac170_manual_email_checks_addresses_and_keeps_one_log_row() -> None:
    """AC-170 (UC-94, BR-156) with the dyeing job order file F-09."""
    seed_master()
    for who in (SALES_FS1, LEAD_FS1):
        account(who)
    with as_user(SALES_FS1):
        created = CreateDyeingJobService(today=TODAY).handle(CreateDyeingJobRequest(customer_name="Ichimura Sangyo"))
        SaveDyeingJobService().handle(_typed(created))
    mailer = FakeMailer()
    request = SendManualEmailRequest(kind="F-09", job_id=created.id, usernames=["lead1"],
                                     addresses=["khach@abc.com", "sai-dia-chi"], message="Gửi anh xem")  # fmt: skip
    with as_user(SALES_FS1), pytest.raises(AppError, match='Email "sai-dia-chi" không đúng dạng'):
        SendManualEmailService(mailer=mailer).handle(request)
    with as_user(SALES_FS1), pytest.raises(AppError, match="Vui lòng chọn ít nhất 1 người nhận."):
        SendManualEmailService(mailer=mailer).handle(request.model_copy(update={"usernames": [], "addresses": []}))
    with as_user(SALES_FS1):
        done = SendManualEmailService(mailer=mailer).handle(request.model_copy(update={"addresses": ["khach@abc.com"]}))
    assert done.message == "Đã gửi email cho 2 người."
    sent = mailer.sent[0]
    assert sent.to == [mail("lead1"), "khach@abc.com"] and sent.attachments[0].filename.endswith(".xlsx")
    assert "Lời nhắn: Gửi anh xem" in mailer.text()
    assert [(r.email_type, r.status) for r in logs()] == [(EmailType.MANUAL, EmailStatus.SENT)]
    with as_user(SALES_FS1), pytest.raises(AppError, match="Báo giá cho Sales|vai trò"):
        SendManualEmailService(mailer=mailer).handle(SendManualEmailRequest(
            kind="F-18", quote=SalesQuoteRequest(codes=["CT-1"]), addresses=["khach@abc.com"]))  # fmt: skip


def test_ac171_mail_failure_keeps_the_work_and_can_be_sent_again() -> None:
    """AC-171 (BR-150, BR-152, UC-96)."""
    seed_master()
    for who in (SALES_FS1, LEAD_FS1, SO):
        account(who)
    broken = FakeMailer('No mailbox to send from: open "Email của tôi" and enter your company e-mail.')
    sent = _submitted(broken)
    assert sent.status == CostsheetStatus.CHO_DUYET
    assert sent.email_warning == (
        "Đã lưu, nhưng chưa gửi được email: Chưa có hộp thư để gửi email: nhờ quản trị viên điền hộp thư chung "
        'của ứng dụng, hoặc tự điền email của bạn ở "Email của tôi". Xem ở Lịch sử email.'
    )
    failed = logs(EmailType.COSTSHEET_WAITING)[0]
    assert failed.status == EmailStatus.FAILED and failed.error.startswith("Chưa có hộp thư")
    with as_user(SO):
        listed = ListEmailLogService().handle(EmailLogRequest())
        assert listed.rows[0].status == "Không gửi được" and listed.rows[0].can_resend
        works = FakeMailer()
        again = ResendEmailService(mailer=works).handle(ResendEmailRequest(log_id=failed.id))
    assert again.message == "Đã gửi lại email cho 1 người." and works.sent[0].subject.endswith("(gửi lại)")
    newest = logs()[0]
    assert newest.status == EmailStatus.SENT and newest.resend_of == failed.id and newest.subject.endswith("(gửi lại)")
    with as_user(SALES_FS1), pytest.raises(AppError, match="Bạn không có quyền"):
        ResendEmailService(mailer=works).handle(ResendEmailRequest(log_id=failed.id))


def test_ac172_switches_missing_addresses_own_rows_and_format() -> None:
    """AC-172 (UC-90, UC-91, BR-149, BR-153, BR-158)."""
    seed_master()
    account(SALES_FS1)
    account(LEAD_FS1)
    account(HEAD, with_email=False)
    with as_user(SALES_FS1):
        settings = GetMyEmailSettingsService().handle(None)
        assert settings.email == mail("sales1") and all(t.enabled for t in settings.types)
        SaveMyEmailSettingsService().handle(SaveMyEmailSettingsRequest(email=mail("sales1"), disabled=["E-13"]))
        assert [t.code for t in GetMyEmailSettingsService().handle(None).types if not t.enabled] == ["E-13"]
        with pytest.raises(AppError, match='Email "abc" không đúng dạng. Ví dụ đúng: ten@thanhcong.com.vn'):
            SaveMyEmailSettingsService().handle(SaveMyEmailSettingsRequest(email="abc"))
        with pytest.raises(AppError, match="Bạn không có quyền"):
            SaveRecipientEmailService().handle(SaveRecipientEmailRequest(username="lead1", email=mail("x")))
    mailer = FakeMailer()
    sent = _submitted(mailer)
    waiting = logs(EmailType.COSTSHEET_WAITING)[0]
    assert waiting.to == [mail("lead1")] and waiting.skipped == ["Head (chưa có email)"]
    with as_user(LEAD_FS1):
        ApproveCostsheetService(mailer=mailer).handle(CostsheetActionRequest(costsheet_id=sent.id))
    assert mailer.sent[-1].to == [mail("sales1")], "E-02 still received"
    SendMorningTasksService(today=date(2026, 12, 1), mailer=mailer).handle(None)
    assert not any(m.to == [mail("sales1")] and "Việc chờ bạn" in m.subject for m in mailer.sent)
    with as_user(SO):
        rows = ListRecipientEmailsService().handle(None).rows
    assert {r.username: r.email for r in rows}["head"] == ""
    with as_user(SALES_FS1):
        mine = ListEmailLogService().handle(EmailLogRequest()).rows
    assert [r.type_label for r in mine] == ["Costsheet đã duyệt / bị trả lại", "Costsheet chờ duyệt"]
    with as_user(SALES_FS2), pytest.raises(AppError):
        ListRecipientEmailsService().handle(None)


def test_ac173_business_rules_of_recipients() -> None:
    """AC-173 / BR-149 pure: actor skipped, duplicates once, switched-off type skipped, team SO -> head only."""
    from backend.features.woven_costing.models.email import AddressBook, AppUser, MailNotice

    book = AddressBook(
        users=(AppUser(username="a", display_name="A", roles=("TRUONG_TEAM", "FS1")),
               AppUser(username="b", display_name="B", roles=("TRUONG_DON_VI",)),
               AppUser(username="c", display_name="C", roles=("TRUONG_TEAM", "FS2"))),
        emails={"a": "a@x.vn", "b": "b@x.vn", "c": "c@x.vn"}, names={"a": "A", "b": "B", "c": "C"},
        disabled=frozenset({("c", "E-01")}),
    )  # fmt: skip
    business = EmailBusiness()
    assert sorted(business.approvers(book, "FS1")) == ["a", "b"] and business.approvers(book, "SO") == ["b"]
    notice = MailNotice(email_type=EmailType.COSTSHEET_WAITING, subject="s", intro="i")
    out = business.resolve(notice, ["a", "b", "b", "c"], book, actor="a", actor_name="A")
    assert out.to == ("b@x.vn",) and out.skipped == ("C (đã tắt loại email này)",)
    assert business.morning_due(date(2026, 12, 1), []) and not business.morning_due(date(2026, 12, 6), [])
