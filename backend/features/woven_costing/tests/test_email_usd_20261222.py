"""Extension 2026-12-22 (b) "email: phần tiếng Anh ghi USD" (BR-207, BR-151): AC-269, AC-271."""

from decimal import Decimal

from backend.features.woven_costing.business.email_business import EmailBusiness, money
from backend.features.woven_costing.models.costsheet_result import CostsheetResult
from backend.features.woven_costing.models.email import EmailType
from backend.features.woven_costing.models.enums import Currency
from backend.features.woven_costing.tests.test_costsheet_mail_20261222 import FACTS, _sheet, _tables
from backend.features.woven_costing.tests.test_email_20261203 import FakeMailer, logs

D = Decimal


def usd_text(value: Decimal) -> str:
    """The English way, 2 decimals: 22600.5 -> "22,600.50"."""
    return f"{value:,.2f}"


def test_ac269_english_part_shows_money_in_usd_with_the_exchange_rate() -> None:
    """AC-269 (BR-207): the English part in USD (2 decimals) with the exchange rate; the Vietnamese part unchanged."""
    sheet = _sheet(FakeMailer())
    sent = logs(EmailType.COSTSHEET_WAITING)[0].notice
    assert sent is not None and sent.english is not None
    assert "Exchange rate" in [f.label for f in sent.english.facts]  # the e-mail really sent at submit
    result, qty = sheet.result, sheet.order_meters or D(0)
    rate = result.exchange_rate
    assert rate > 0
    english = EmailBusiness().costsheet_waiting(sheet).english
    assert english is not None
    facts = {f.label: f.value for f in english.facts}
    assert facts["Exchange rate"] == f"{money(rate).replace('.', ',')} VND/USD"
    assert facts["Order revenue (USD)"] == usd_text(result.sell_price_vnd * qty / rate)
    assert facts["Order GP (USD)"] == usd_text(result.gp * qty / rate)
    assert facts["Selling price (/m)"] == f"{usd_text(result.sell_price_vnd / rate)} USD"
    labels = [f.label for f in english.facts]
    assert labels.index("Exchange rate") == labels.index("Selling price (/m)") + 1
    tables = _tables(english)
    cost = tables["Cost breakdown by department"]
    assert list(cost[0]) == ["Item", "USD/m", "Whole order (USD)", "Proportion"]
    assert cost[-1]["Proportion"] == "100.0%"
    assert cost[-1]["USD/m"] == usd_text(result.cogs_vnd / rate)
    yarns = tables["Yarn details"]
    assert "Price (USD/kg)" in yarns[0] and "Amount (USD)" in yarns[0] and "USD/m" in yarns[0]
    assert not any("VND" in k for k in yarns[0])
    total = sum((y.amount for y in result.yarn_lines), D(0))
    assert yarns[-1]["Amount (USD)"] == usd_text(total / rate)
    price = tables["Price and profit"]
    assert all(list(r) == ["Item", "USD/m"] for r in price)
    assert price[0]["USD/m"] == usd_text(result.sell_price_vnd / rate)
    assert price[3]["USD/m"].endswith("%")
    for _, rows in english.extra_tables:
        for row in rows:
            for key, value in row.items():
                if key != "Entered price":
                    assert "VND" not in key and "VND" not in value, (key, value)
    # the Vietnamese part keeps VND (AC-265)
    vi = EmailBusiness().costsheet_waiting(sheet)
    assert [f.label for f in vi.facts] == FACTS
    assert list(_tables(vi)["Chi phí từng ngành"][0]) == ["Khoản", "đ/m", "Cả đơn (đ)", "Tỷ trọng"]


def test_ac269_not_calculated_leaves_usd_blank() -> None:
    """AC-269 (BR-207): a costsheet not calculated has no tables and blank USD amounts."""
    sheet = _sheet(FakeMailer())
    english = EmailBusiness().costsheet_waiting(sheet.model_copy(update={"result": CostsheetResult()})).english
    assert english is not None and all(rows == () for _, rows in english.extra_tables)
    facts = {f.label: f.value for f in english.facts}
    assert facts["Exchange rate"] == "" and facts["Order revenue (USD)"] == "" and facts["Order GP (USD)"] == ""


def test_ac271_decided_mail_shows_usd_price_with_2_decimals() -> None:
    """AC-271 (BR-151): E-02 shows "2,26 USD" ("2.26 USD" in English); a VND price stays as before."""
    sheet = _sheet(FakeMailer())
    emails = EmailBusiness()
    in_usd = sheet.model_copy(update={"price": sheet.price.model_copy(
        update={"sell_price_input": D("2.26"), "sell_price_currency": Currency.USD})})  # fmt: skip
    decided = emails.costsheet_decided(in_usd, approved=True, by_name="Trưởng team")
    assert {f.label: f.value for f in decided.facts}["Đơn giá bán (/m)"] == "2,26 USD"
    assert decided.english is not None
    assert {f.label: f.value for f in decided.english.facts}["Selling price (/m)"] == "2.26 USD"
    waiting = emails.costsheet_waiting(in_usd)
    assert {f.label: f.value for f in waiting.facts}["Đơn giá bán (/m)"] == "2,26 USD"
    assert waiting.english is not None
    assert {f.label: f.value for f in waiting.english.facts}["Selling price (/m)"] == "2.26 USD"
    in_vnd = sheet.model_copy(update={"price": sheet.price.model_copy(
        update={"sell_price_input": D(60545), "sell_price_currency": Currency.VND})})  # fmt: skip
    plain = emails.costsheet_decided(in_vnd, approved=True, by_name="Trưởng team")
    assert {f.label: f.value for f in plain.facts}["Đơn giá bán (/m)"] == "60.545 VND"
