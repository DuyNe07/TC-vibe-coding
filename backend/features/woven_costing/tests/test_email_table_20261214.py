"""Extension 2026-12-14 (b) "email phiếu gia công chờ duyệt" (BR-192, BR-193): AC-242..AC-245."""

from decimal import Decimal

from backend.features.woven_costing.business.email_business import EmailBusiness
from backend.features.woven_costing.business.translation_business import VIETNAMESE
from backend.features.woven_costing.dto.dyeing_job_dto import CreateDyeingJobRequest, DyeingJobActionRequest
from backend.features.woven_costing.models.dyeing_job import (
    DyeingJob,
    DyeingJobLine,
    DyeingJobLineResult,
    DyeingJobResult,
)
from backend.features.woven_costing.models.email import EmailType
from backend.features.woven_costing.services.create_dyeing_job_service import CreateDyeingJobService
from backend.features.woven_costing.services.return_dyeing_job_service import ReturnDyeingJobService
from backend.features.woven_costing.services.save_dyeing_job_service import SaveDyeingJobService
from backend.features.woven_costing.services.submit_dyeing_job_service import SubmitDyeingJobService
from backend.features.woven_costing.tests.helpers import HEAD, LEAD_FS1, SALES_FS1, TODAY, as_user, seed_master
from backend.features.woven_costing.tests.test_dyeing_job_20261125 import _typed
from backend.features.woven_costing.tests.test_email_20261203 import FakeMailer, _submitted, account, logs, mail

D = Decimal
CODES = ("MA-001", "MA-002", "MA-003")
COLUMNS = ["STT", "Mã hàng", "Style", "OC", "Số lượng (m)", "Giá gia công (đ/m)", "Giá vốn (đ/m)", "Thành tiền (đ)",
           "%GP"]  # fmt: skip
COLUMNS_EN = ["No.", "Item code", "Style", "OC", "Quantity (m)", "Job price (VND/m)", "Cost (VND/m)", "Amount (VND)",
              "%GP"]  # fmt: skip
SIGN = "Best regards / Trân trọng,"


def _submit_job(mailer: FakeMailer, with_email: bool = True) -> str:
    """Sales FS1 submits a dyeing job of 3 lines (quantities 1.000 / 2.000 / 3.000 m)."""
    seed_master()
    account(SALES_FS1, with_email=with_email)
    for who in (LEAD_FS1, HEAD):
        account(who)
    with as_user(SALES_FS1):
        created = CreateDyeingJobService(today=TODAY).handle(CreateDyeingJobRequest(customer_name="Ichimura Sangyo"))
        typed = _typed(created)
        first = typed.lines[0]
        lines = [first.model_copy(update={"item_code": code, "quantity_m": D(1000 * n)})
                 for n, code in enumerate(CODES, start=1)]  # fmt: skip
        SaveDyeingJobService().handle(typed.model_copy(update={"lines": lines}))
        SubmitDyeingJobService(mailer=mailer).handle(DyeingJobActionRequest(job_id=created.id))
    return created.id


def test_ac242_job_waiting_has_the_price_of_every_item_in_both_languages() -> None:
    """AC-242 (BR-192, BR-180)."""
    mailer = FakeMailer()
    _submit_job(mailer)
    notice = logs(EmailType.JOB_WAITING)[0].notice
    assert notice is not None and notice.english is not None
    assert notice.table_title == "Bảng giá chi tiết từng mã hàng"
    rows = list(notice.table)
    assert len(rows) == 4 and all(list(r) == COLUMNS for r in rows)
    assert [r["Mã hàng"] for r in rows] == [*CODES, "Tổng"] and [r["STT"] for r in rows] == ["1", "2", "3", ""]
    assert rows[0]["Số lượng (m)"] == "1.000" and rows[-1]["Số lượng (m)"] == "6.000"
    assert all(r["Giá gia công (đ/m)"] and r["Giá vốn (đ/m)"] and r["Thành tiền (đ)"] for r in rows[:3])
    facts = {f.label: f.value for f in notice.facts}
    assert rows[-1]["%GP"] == facts["%GP"] and rows[-1]["Thành tiền (đ)"] == facts["Tổng giá gia công (đ)"]
    english = notice.english
    assert english.table_title == "Price details by item"
    en_rows = list(english.table)
    assert all(list(r) == COLUMNS_EN for r in en_rows) and en_rows[-1]["Item code"] == "Total"
    assert en_rows[0]["Quantity (m)"] == "1,000" and en_rows[-1]["Quantity (m)"] == "6,000"
    assert en_rows[-1]["%GP"] == rows[-1]["%GP"].replace(",", ".")
    assert not any(VIETNAMESE.search(k) or VIETNAMESE.search(v) for r in en_rows for k, v in r.items())
    text = mailer.text()
    assert "PRICE DETAILS BY ITEM" in text and "BẢNG GIÁ CHI TIẾT TỪNG MÃ HÀNG" in text  # titles in capitals
    assert text.index("MA-001") < text.index("MA-002") < text.index("MA-003")


def test_ac243_job_waiting_is_signed_by_the_submitter() -> None:
    """AC-243 (BR-193): name + saved address, only once, at the end after the Vietnamese part."""
    mailer = FakeMailer()
    _submit_job(mailer)
    notice = logs(EmailType.JOB_WAITING)[0].notice
    assert notice is not None and notice.signature == (SIGN, SALES_FS1.full_name, mail("sales1"))
    text = mailer.text()
    assert text.count(SIGN) == 1
    assert text.index("BẢNG GIÁ CHI TIẾT TỪNG MÃ HÀNG") < text.index(SIGN) < text.index(mail("sales1"))
    assert text.index(SIGN) < text.rindex(SALES_FS1.full_name)


def test_ac243_without_saved_address_only_the_name() -> None:
    """AC-243 (BR-193): no address saved in the app -> the name only."""
    mailer = FakeMailer()
    _submit_job(mailer, with_email=False)
    notice = logs(EmailType.JOB_WAITING)[0].notice
    assert notice is not None and notice.signature == (SIGN, SALES_FS1.full_name)
    assert mail("sales1") not in mailer.text()


def test_ac244_costsheet_waiting_and_job_returned_unchanged() -> None:
    """AC-244 (BR-192, BR-193 – giữ như cũ): E-01 and E-04 have no item price table and no signature."""
    mailer = FakeMailer()
    job_id = _submit_job(mailer)
    with as_user(LEAD_FS1):
        ReturnDyeingJobService(mailer=mailer).handle(DyeingJobActionRequest(job_id=job_id, reason="Thiếu giá"))
    _submitted(mailer)
    for kind in (EmailType.COSTSHEET_WAITING, EmailType.JOB_DECIDED):
        found = logs(kind)
        assert found, kind
        notice = found[0].notice
        assert notice is not None and notice.table == () and notice.signature == ()
        assert notice.table_title == ""
    assert sum(text.count(SIGN) for text in (mailer.text(i) for i in range(len(mailer.sent)))) == 1


def test_ac245_more_than_200_lines_are_capped_and_the_total_covers_all() -> None:
    """AC-245 (BR-192, BR-151)."""
    count = 205
    lines = [DyeingJobLine(item_code=f"M{n:03d}", quantity_m=D(10), job_price_vnd=D(100)) for n in range(1, count + 1)]
    done = [DyeingJobLineResult(cost_per_m=D(90), revenue=D(1000), gp_pct=D("0.1")) for _ in lines]
    job = DyeingJob(job_no="GC-TEST-2026-00001", costing_date=TODAY, customer_name="Ichimura Sangyo", lines=lines,
                    result=DyeingJobResult(calculated=True, lines=done, total_revenue=D(205000), gp_pct=D("0.1")))  # fmt: skip
    notice = EmailBusiness().job_waiting(job, "Sales1")
    rows = list(notice.table)
    assert len(rows) == 202 and rows[199]["Mã hàng"] == "M200"
    assert rows[200]["STT"] == "còn 5 dòng, xem trong app"
    assert rows[201]["Mã hàng"] == "Tổng" and rows[201]["Số lượng (m)"] == "2.050"
    assert rows[201]["Thành tiền (đ)"] == "205.000" and rows[201]["%GP"] == "10,0%"
    assert notice.english is not None and notice.english.table[200]["No."] == "5 more rows, see in the app"
    assert notice.signature == (SIGN, "Sales1")
