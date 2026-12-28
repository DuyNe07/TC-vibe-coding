"""Repair 2026-12-28: e-mail E-12 uses the report rate of the year (BR-200) and the grand total (BR-122), like the
screen and the attached Excel file."""

from decimal import Decimal
from io import BytesIO

import pytest
from openpyxl import load_workbook

from backend.features.woven_costing.business.email_business import EmailBusiness, decimal2, money
from backend.features.woven_costing.dto.master_dto import SaveReportRateRequest
from backend.features.woven_costing.dto.revenue_dto import RevenueReportRequest
from backend.features.woven_costing.models.enums import ReportDepartment
from backend.features.woven_costing.models.revenue_report import RevenueReport, RevenueTotals, UnitCosts
from backend.features.woven_costing.services.recalculate_revenue_report_service import RecalculateRevenueReportService
from backend.features.woven_costing.services.save_report_rate_service import SaveReportRateService
from backend.features.woven_costing.services.save_revenue_report_service import SaveRevenueReportService
from backend.features.woven_costing.tests.helpers import SO, as_user, seed_master
from backend.features.woven_costing.tests.test_department_review_20261202 import TCDN, _oc
from backend.features.woven_costing.tests.test_email_20261203 import FakeMailer, account
from backend.features.woven_costing.tests.test_revenue_report_20261202 import _approved, _file

D = Decimal


def _report(department: ReportDepartment, report_rate: Decimal | None) -> RevenueReport:
    totals = RevenueTotals(meters=D(415376), company_revenue=D(602_666_466), job_revenue=D(16_000_000),
                           job_gp=D(2_000_000), total_revenue=D(618_666_466), items=UnitCosts(labor=D(24_200_000)))  # fmt: skip
    return RevenueReport(department=department, month=12, year=2026, uploaded_by="tua", totals=totals,
                         exchange_rate=D(25860), report_rate=report_rate)  # fmt: skip


@pytest.mark.parametrize("department", list(ReportDepartment))
def test_mail_uses_the_rate_of_the_year_and_the_grand_total(department: ReportDepartment) -> None:
    notice = EmailBusiness().revenue_report(_report(department, D(24200)), 0)
    rows = {r["Chỉ tiêu"]: r for r in notice.table}
    assert "tỷ giá 24.200 đ/USD" in notice.intro
    assert rows["DT hàng công ty"]["USD"] == "24.903,57"
    assert rows["Tổng doanh thu"]["VND"] == "620.666.466"  # company + job + job gap
    assert rows["Tổng doanh thu"]["USD"] == decimal2(D(620_666_466) / 24200)
    items = {r["Khoản"]: r for r in dict(notice.extra_tables)["Tổng 8 khoản"]}
    assert items["Tổng"]["USD"] == "1.000,00"


def test_mail_without_a_rate_of_the_year_leaves_usd_empty() -> None:
    notice = EmailBusiness().revenue_report(_report(ReportDepartment.TCDN, None), 0)
    assert "tỷ giá" not in notice.intro and all(r["USD"] == "" for r in notice.table)


def test_saved_and_recalculated_mail_equal_the_screen_and_the_attached_file() -> None:
    seed_master()  # rate of the month = 26.000
    account(TCDN)
    account(SO)
    _approved(_oc(1))
    mailer = FakeMailer()
    with as_user(TCDN):
        saved = SaveRevenueReportService(mailer=mailer).handle(_file([[_oc(1), "", 1000]]))
    total = saved.totals.grand_total
    assert total > 0 and saved.report_rate == D(24200)
    assert "tỷ giá 24.200 đ/USD" in mailer.text() and "26.000" not in mailer.text()
    assert money(total) in mailer.text() and decimal2(total / 24200) in mailer.text()
    book = load_workbook(BytesIO(mailer.sent[0].attachments[0].content))
    summary = {row[0]: row for row in book["BCDT_SO"].iter_rows(min_row=2, values_only=True)}
    assert decimal2(D(str(summary["Tổng doanh thu"][2]))) == decimal2(total / 24200)
    with as_user(SO):
        SaveReportRateService().handle(SaveReportRateRequest(year=2026, rate=D(25000)))
    with as_user(TCDN):
        RecalculateRevenueReportService(mailer=mailer).handle(
            RevenueReportRequest(department=ReportDepartment.TCDN, month=11, year=2026)
        )
    assert "tỷ giá 25.000 đ/USD" in mailer.text() and decimal2(total / 25000) in mailer.text()
