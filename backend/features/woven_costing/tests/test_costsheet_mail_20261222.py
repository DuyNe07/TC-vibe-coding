"""Extension 2026-12-22 "email costsheet chờ duyệt theo mẫu" (BR-205): AC-265, AC-266, AC-268."""

from decimal import Decimal

from backend.features.woven_costing.business.email_business import EmailBusiness, money
from backend.features.woven_costing.business.translation_business import VIETNAMESE
from backend.features.woven_costing.models.costsheet import Costsheet
from backend.features.woven_costing.models.costsheet_result import CostsheetResult
from backend.features.woven_costing.models.email import EmailType
from backend.features.woven_costing.models.enums import SaleForm
from backend.features.woven_costing.repositories.costsheet_repository import CostsheetRepository
from backend.features.woven_costing.tests.helpers import HEAD, LEAD_FS1, SALES_FS1, seed_master
from backend.features.woven_costing.tests.test_email_20261203 import FakeMailer, _submitted, account, logs

D = Decimal
FACTS = ["Số phiếu", "Phiên bản", "Mã vải", "Khách hàng", "Người lập", "Số lượng (m)", "Đơn giá bán (/m)",
         "Doanh thu cả đơn (đ)", "GP cả đơn (đ)", "GP%"]  # fmt: skip
TITLES = ["Chi phí từng ngành", "Chi tiết sợi", "Giá bán và lợi nhuận"]
TITLES_EN = ["Cost breakdown by department", "Yarn details", "Price and profit"]
PRICE_ROWS = ["Giá bán", "Giá vốn", "GP", "GP%", "S&A", "Commission", "F&I", "Lãi vay", "OP", "OP%", "Giá có VAT"]
YARN_COLUMNS = ["STT", "Hướng", "Tên sợi", "Tỷ lệ", "Giá nhập", "Giá (đ/kg)", "Sợi cặn", "Thuế", "Số kg",
                "Thành tiền (đ)", "đ/m"]  # fmt: skip
COST_ROWS = {
    SaleForm.GREIGE: ["Sợi", "Dệt (gồm Se, Hồ)", "Thanh lý B/C (trừ)", "Chi phí phát sinh", "Giá vốn"],
    SaleForm.FINISHED: ["Sợi", "Dệt (gồm Se, Hồ)", "Nhuộm", "Thanh lý B/C (trừ)", "Chi phí phát sinh", "Giá vốn"],
    SaleForm.DYED: ["Mộc mua", "Nhuộm", "Thanh lý B/C (trừ)", "Chi phí phát sinh", "Giá vốn"],
    SaleForm.WEAVING_JOB: ["Dệt (gồm Se, Hồ)", "Chi phí phát sinh", "Giá vốn"],
    SaleForm.DYEING_JOB: ["Nhuộm", "Chi phí phát sinh", "Giá vốn"],
}


def _sheet(mailer: FakeMailer) -> Costsheet:
    """Sales FS1 submits a Vải Thành Phẩm costsheet of 10.000 m (the shared test costsheet)."""
    seed_master()
    for who in (SALES_FS1, LEAD_FS1, HEAD):
        account(who)
    response = _submitted(mailer)
    return next(c for c in CostsheetRepository().list_all() if c.id == response.id)


def _tables(notice) -> dict[str, list[dict[str, str]]]:  # type: ignore[no-untyped-def]
    return {title: list(rows) for title, rows in notice.extra_tables}


def test_ac265_costsheet_waiting_has_cost_yarn_price_tables_in_both_languages() -> None:
    """AC-265 (BR-205, BR-180)."""
    mailer = FakeMailer()
    sheet = _sheet(mailer)
    notice = logs(EmailType.COSTSHEET_WAITING)[0].notice
    assert notice is not None and notice.english is not None
    facts = {f.label: f.value for f in notice.facts}
    assert list(facts) == FACTS
    result = sheet.result
    assert facts["Số lượng (m)"] == "10.000"
    assert facts["Doanh thu cả đơn (đ)"] == money(result.sell_price_vnd * D(10000))
    assert facts["GP cả đơn (đ)"] == money(result.gp * D(10000))
    assert [title for title, _ in notice.extra_tables] == TITLES
    tables = _tables(notice)
    cost = tables["Chi phí từng ngành"]
    assert [r["Khoản"] for r in cost] == COST_ROWS[SaleForm.FINISHED]
    assert cost[-1]["Tỷ trọng"] == "100,0%" and cost[-1]["đ/m"] == money(result.cogs_vnd)
    assert cost[0]["Cả đơn (đ)"] == money(result.yarn_total) and cost[3]["Cả đơn (đ)"].startswith("-")
    yarns = tables["Chi tiết sợi"]
    assert len(yarns) == len(sheet.yarn_lines) + 1 and all(list(r) == YARN_COLUMNS for r in yarns)
    assert yarns[0]["Hướng"] in ("Dọc", "Ngang") and yarns[-1]["STT"] == "Tổng"
    assert yarns[-1]["Thành tiền (đ)"] == money(sum((y.amount for y in result.yarn_lines), D(0)))
    price = tables["Giá bán và lợi nhuận"]
    assert [r["Khoản"] for r in price] == PRICE_ROWS
    assert price[0]["đ/m"] == money(result.sell_price_vnd) and price[3]["USD/m"] == ""
    assert price[0]["USD/m"].count(",") == 1 and len(price[0]["USD/m"].split(",")[1]) == 4
    english = notice.english
    assert [title for title, _ in english.extra_tables] == TITLES_EN
    en_facts = {f.label: f.value for f in english.facts}
    assert en_facts["Quantity (m)"] == "10,000"
    for _, rows in english.extra_tables:
        assert not any(VIETNAMESE.search(k) or VIETNAMESE.search(v) for r in rows for k, v in r.items())
    text = mailer.text()
    assert "COST BREAKDOWN BY DEPARTMENT" in text and "CHI PHÍ TỪNG NGÀNH" in text
    assert text.index("COST BREAKDOWN BY DEPARTMENT") < text.index("CHI PHÍ TỪNG NGÀNH")


def test_ac266_rows_follow_the_sale_form() -> None:
    """AC-266 (BR-205): the departments of each sale form; the yarn table only for Mộc / Vải Thành Phẩm."""
    sheet = _sheet(FakeMailer()).model_copy(update={"greige_buy_price": D(30000)})
    emails = EmailBusiness()
    for form, names in COST_ROWS.items():
        notice = emails.costsheet_waiting(sheet.model_copy(update={"sale_form": form}))
        tables = _tables(notice)
        assert [r["Khoản"] for r in tables["Chi phí từng ngành"]] == names, form
        assert bool(tables["Chi tiết sợi"]) is (form in (SaleForm.GREIGE, SaleForm.FINISHED)), form
    dyed = _tables(emails.costsheet_waiting(sheet.model_copy(update={"sale_form": SaleForm.DYED})))
    assert dyed["Chi phí từng ngành"][0]["Cả đơn (đ)"] == money(D(30000) * sheet.result.greige_meters)


def test_ac268_decided_mail_unchanged_and_not_calculated_has_no_tables() -> None:
    """AC-268 (BR-151 – E-02 giữ như cũ): no new facts / tables; a costsheet not calculated has no tables."""
    sheet = _sheet(FakeMailer())
    emails = EmailBusiness()
    decided = emails.costsheet_decided(sheet, approved=False, by_name="Trưởng team", reason="Thiếu giá")
    assert [f.label for f in decided.facts] == [x for x in FACTS if x not in FACTS[5:6] + FACTS[7:9]]
    assert decided.extra_tables == () and decided.table == () and decided.signature == ()
    blank = emails.costsheet_waiting(sheet.model_copy(update={"result": CostsheetResult()}))
    assert all(rows == () for _, rows in blank.extra_tables)
    facts = {f.label: f.value for f in blank.facts}
    assert facts["Doanh thu cả đơn (đ)"] == "" and facts["GP cả đơn (đ)"] == ""
