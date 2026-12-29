"""E-mail of the app (extension 2026-12-03): who gets which e-mail (BR-148, BR-149), what it says (BR-151, BR-154,
BR-155), the checks of the addresses and of the hand-sent e-mail (BR-153, BR-156) and who sees what (BR-158).
Pure: the services load the users, addresses and documents and send through ``repositories.email_data.deliver``."""

import re
from collections.abc import Iterable, Sequence
from datetime import date
from decimal import Decimal

from backend.core.base import BaseBusiness, BaseBusinessRule
from backend.core.current_user import CurrentUser
from backend.features.woven_costing.business.translation_business import TranslationBusiness
from backend.features.woven_costing.constants import FEATURE_KEY
from backend.features.woven_costing.models.checks import Check
from backend.features.woven_costing.models.costsheet import Costsheet
from backend.features.woven_costing.models.department_review import ReviewItem, SalesRequest
from backend.features.woven_costing.models.dyeing_job import DyeingJob
from backend.features.woven_costing.models.email import (
    MAIL_WORDS,
    SUBJECT_PREFIX,
    AddressBook,
    AppUser,
    EmailLog,
    EmailType,
    MailNotice,
    NoticeFact,
    Outgoing,
)
from backend.features.woven_costing.models.enums import (
    JOB_FORMS,
    NO_DYEING_FORMS,
    Currency,
    QuoteRequestKind,
    QuoteRequestStatus,
    ReviewDocType,
    RoleCode,
    SaleForm,
    YarnDirection,
)
from backend.features.woven_costing.models.quote_request import QuoteRequest
from backend.features.woven_costing.models.revenue_report import ITEM_FIELDS, RevenueReport
from backend.features.woven_costing.models.user_language import AppLanguage

EMAIL_PATTERN = re.compile(r"^[^@\s<>,;\"]+@[^@\s<>,;\"]+\.[^@\s<>,;\"]+$")
MAX_EMAIL_LENGTH = 254
MAX_TABLE_ROWS = 200  # BR-151
MAX_RECIPIENTS = 100  # BR-156
MAX_MESSAGE = 1000
ZERO = Decimal(0)
ITEM_LABELS = dict(zip(ITEM_FIELDS, ("Nhân công", "Khấu hao", "Điện", "Vật tư", "CPQL", "Hóa chất", "Nhiên liệu",
                                     "GC ngoài"), strict=True))  # fmt: skip
QUOTERS = {
    QuoteRequestKind.CHEMICAL: RoleCode.TCDN_BAO_GIA_HC.value,
    QuoteRequestKind.PROCESS: RoleCode.TCDN_BAO_GIA_QT.value,
}
REPORT_ROLES = {"Nhuộm HCM": RoleCode.NGANH_NHUOM_HCM.value, "Nhuộm TCDN": RoleCode.NGANH_NHUOM_TCDN.value,
                "Dệt HCM": RoleCode.NGANH_DET_HCM.value}  # fmt: skip
# pages the links open (slugs of the manifest)
COSTSHEET_PAGE, JOB_PAGE, TASKS_PAGE = "costsheet", "gia-cong-nhuom", "viec-cho-toi"
CHEMICAL_QUOTES_PAGE, ITEM_QUOTES_PAGE = "bao-gia-hoa-chat", "bao-gia-tung-mat-hang"
REQUESTS_PAGE, SALES_REQUESTS_PAGE, REVENUE_PAGE, PRICES_PAGE = (
    "yeu-cau-bao-gia", "yeu-cau-sales", "bao-cao-doanh-thu", "don-gia-hoa-chat",
)  # fmt: skip


class EmailFormatRule(BaseBusinessRule[Check]):
    code = "BR-153"
    message = "Email không đúng dạng. Ví dụ đúng: ten@thanhcong.com.vn"

    def is_satisfied_by(self, target: Check) -> bool:
        return target.ok

    def describe_violation(self, target: Check) -> str:
        return f'Email "{target.text}" không đúng dạng. Ví dụ đúng: ten@thanhcong.com.vn'


class RecipientRequiredRule(BaseBusinessRule[Check]):
    code = "BR-156"
    message = "Vui lòng chọn ít nhất 1 người nhận."

    def is_satisfied_by(self, target: Check) -> bool:
        return target.ok


class RecipientLimitRule(BaseBusinessRule[Check]):
    code = "BR-156"
    message = "Tối đa 100 người nhận mỗi email."

    def is_satisfied_by(self, target: Check) -> bool:
        return target.ok


class MessageLengthRule(BaseBusinessRule[Check]):
    code = "BR-156"
    message = "Lời nhắn tối đa 1.000 ký tự."

    def is_satisfied_by(self, target: Check) -> bool:
        return target.ok


class EmailOwnerRule(BaseBusinessRule[Check]):
    code = "BR-158"
    message = "Bạn không có quyền xem / sửa email của người khác."

    def is_satisfied_by(self, target: Check) -> bool:
        return target.ok


def money(value: Decimal | None) -> str:
    """1234567.4 -> "1.234.567" (Vietnamese grouping)."""
    if value is None:
        return ""
    return f"{value:,.0f}".replace(",", ".")


def decimal2(value: Decimal | None) -> str:
    if value is None:
        return ""
    return f"{value:,.2f}".replace(",", "#").replace(".", ",").replace("#", ".")


def percent(rate: Decimal | None) -> str:
    """0.123 -> "12,3%" (rates are stored 0..1)."""
    if rate is None:
        return ""
    return f"{rate * 100:.1f}%".replace(".", ",")


def in_usd(value: Decimal | None, rate: Decimal | None) -> str:
    """BR-207: an amount in VND shown in USD (/ exchange rate), 2 decimals; "" without a rate."""
    if value is None or not rate:
        return ""
    return decimal2(value / rate)


def subject(text: str) -> str:
    return f"{SUBJECT_PREFIX} {text}"


def capped(rows: Sequence[dict[str, str]]) -> tuple[dict[str, str], ...]:
    """BR-151: at most 200 rows, then "còn <n> dòng, xem trong app"."""
    if len(rows) <= MAX_TABLE_ROWS:
        return tuple(rows)
    first = next(iter(rows[0]), "Ghi chú")
    rest = len(rows) - MAX_TABLE_ROWS
    return (*rows[:MAX_TABLE_ROWS], {first: f"còn {rest} dòng, xem trong app"})


class EmailBusiness(BaseBusiness):
    def rules(self) -> Sequence[BaseBusinessRule[Check]]:
        return (EmailFormatRule(), RecipientRequiredRule(), RecipientLimitRule(), MessageLengthRule(), EmailOwnerRule())

    # ---------- BR-153 / BR-156 / BR-158 ----------
    def is_email(self, value: str) -> bool:
        text = value.strip()
        return bool(text) and len(text) <= MAX_EMAIL_LENGTH and bool(EMAIL_PATTERN.match(text))

    def clean_email(self, value: str) -> str:
        EmailFormatRule().check(Check(ok=self.is_email(value), text=value.strip()))
        return value.strip().lower()

    def ensure_manual(self, addresses: Sequence[str], message: str) -> list[str]:
        """BR-156: at least one, at most 100 recipients, each well formed, message ≤ 1.000 characters."""
        cleaned = list(dict.fromkeys(a.strip().lower() for a in addresses if a.strip()))
        RecipientRequiredRule().check(Check(ok=bool(cleaned)))
        for address in cleaned:
            self.clean_email(address)
        RecipientLimitRule().check(Check(ok=len(cleaned) <= MAX_RECIPIENTS))
        MessageLengthRule().check(Check(ok=len(message.strip()) <= MAX_MESSAGE))
        return cleaned

    def ensure_recipients(self, to_count: int, cc_count: int) -> None:
        """BR-226: at least one Người nhận, at most 100 with the CC."""
        RecipientRequiredRule().check(Check(ok=to_count > 0))
        RecipientLimitRule().check(Check(ok=to_count + cc_count <= MAX_RECIPIENTS))

    def ensure_own(self, roles: frozenset[str], me: str, username: str) -> None:
        """BR-153 / BR-158: a user changes only his own address and switches; SO changes everybody's."""
        EmailOwnerRule().check(Check(ok=RoleCode.SO.value in roles or me.lower() == username.strip().lower()))

    def can_see_log(self, roles: frozenset[str], me: str, log: EmailLog, my_email: str = "") -> bool:
        """BR-158 UC-95: SO sees every row; the others the rows they sent or received."""
        if RoleCode.SO.value in roles:
            return True
        if log.sent_by.lower() == me.lower():
            return True
        return bool(my_email) and my_email.lower() in {a.lower() for a in (*log.to, *log.cc)}

    def can_resend(self, roles: frozenset[str], me: str, log: EmailLog) -> bool:
        """BR-158 UC-96: SO; the sender of a hand-sent e-mail (E-14). Only rows that kept their content."""
        if log.notice is None:
            return False
        return RoleCode.SO.value in roles or (log.email_type == EmailType.MANUAL and log.sent_by.lower() == me.lower())

    def ensure_resend(self, roles: frozenset[str], me: str, log: EmailLog) -> None:
        EmailOwnerRule().check(Check(ok=self.can_resend(roles, me, log)))

    # ---------- recipients (BR-148, BR-149) ----------
    def holders(self, book: AddressBook, roles: Iterable[str]) -> list[str]:
        wanted = set(roles)
        return [u.username for u in book.users if wanted & set(u.roles)]

    def approvers(self, book: AddressBook, team: str) -> list[str]:
        """E-01 / E-03 (BR-53 without SO): the team leaders of the document team + the heads of the unit; a document
        of team "SO" only the heads of the unit."""
        found = self.holders(book, (RoleCode.TRUONG_DON_VI.value,))
        if team and team != RoleCode.SO.value:
            found += [u.username for u in book.users if RoleCode.TRUONG_TEAM.value in u.roles and team in u.roles]
        return found

    def job_approvers(self, book: AddressBook, team: str) -> list[str]:
        """E-03 (BR-217, 2026-12-22 (e)): the approvers of the team + the leaders of the team Gia công nhuộm."""
        found = self.approvers(book, team)
        leads = {RoleCode.TRUONG_TEAM.value, RoleCode.GCN.value}
        return found + [u.username for u in book.users if leads <= set(u.roles) and u.username not in found]

    @staticmethod
    def waiting_recipients(approvers: list[str], book: AddressBook, submitter: str) -> list[str]:
        """E-01 / E-03 (BR-148, BR-191): the approvers, never the submitter himself, unless he switched on "Nhận bản
        sao khi tôi gửi duyệt" (then once, as one of the recipients; pass ``keep_actor=True`` to ``resolve``)."""
        me = submitter.strip().lower()
        found = [u for u in approvers if u.strip().lower() != me]
        return [*found, submitter] if me in book.copy_on_submit else found

    def resolve(
        self,
        notice: MailNotice,
        usernames: Iterable[str],
        book: AddressBook,
        actor: str,
        actor_name: str,
        *,
        attachment_kind: str = "",
        attachment_ref: dict[str, str] | None = None,
        keep_actor: bool = False,
    ) -> Outgoing:
        """BR-149: never the actor (BR-191: E-01 / E-03 keep the submitter, ``keep_actor``), skip the people without
        address or with the type switched off; one e-mail per address."""
        to: list[str] = []
        names: list[str] = []
        skipped: list[str] = []
        seen: set[str] = set()
        users: list[str] = []
        for username in usernames:
            key = username.strip().lower()
            if not key or key in seen:
                continue
            seen.add(key)
            name = book.names.get(key, username)
            if key == actor.lower() and not keep_actor:
                continue
            users.append(key)
            address = book.emails.get(key, "")
            if not address:
                skipped.append(f"{name} (chưa có email)")
            elif (key, notice.email_type.value) in book.disabled:
                skipped.append(f"{name} (đã tắt loại email này)")
            elif address.lower() not in {a.lower() for a in to}:
                to.append(address)
                names.append(name)
        return Outgoing(notice=notice, to=tuple(to), to_names=tuple(names), skipped=tuple(skipped), sent_by=actor,
                        sent_by_name=actor_name, attachment_kind=attachment_kind,
                        attachment_ref=attachment_ref or {}, to_users=tuple(users))  # fmt: skip

    def resend(self, log: EmailLog, book: AddressBook, actor: str, actor_name: str) -> Outgoing:
        """BR-157: same type and content, subject + "(gửi lại)"; recipients again through BR-149 (E-14: the same
        addresses as the first time)."""
        assert log.notice is not None
        title = log.subject if log.subject.endswith("(gửi lại)") else f"{log.subject} (gửi lại)"
        notice = log.notice.model_copy(update={"subject": title})
        if log.email_type == EmailType.MANUAL:
            return Outgoing(notice=notice, to=tuple(log.to), to_names=tuple(log.to_names), cc=tuple(log.cc),
                            sent_by=actor, sent_by_name=actor_name, strict=True, attachment_kind=log.attachment_kind,
                            attachment_ref=dict(log.attachment_ref))  # fmt: skip
        if log.email_type == EmailType.REVENUE_REPORT and log.to:  # 2026-12-28: the people of that time, CC too
            return Outgoing(notice=notice, to=tuple(log.to), to_names=tuple(log.to_names), cc=tuple(log.cc),
                            to_users=tuple(log.to_users), sent_by=actor, sent_by_name=actor_name,
                            attachment_kind=log.attachment_kind, attachment_ref=dict(log.attachment_ref))  # fmt: skip
        users = log.to_users or [u.username for u in book.users if book.emails.get(u.username.lower(), "").lower()
                                 in {a.lower() for a in log.to}]  # fmt: skip
        outgoing = self.resolve(notice, users, book, actor="", actor_name=actor_name,
                                attachment_kind=log.attachment_kind, attachment_ref=dict(log.attachment_ref))  # fmt: skip
        return outgoing.model_copy(update={"sent_by": actor})

    # ---------- what the e-mails say (BR-151) ----------
    def _sheet_facts(self, sheet: Costsheet) -> tuple[NoticeFact, ...]:
        price = sheet.price
        currency = price.sell_price_currency.value if price.sell_price_currency else ""
        shown = decimal2 if price.sell_price_currency == Currency.USD else money  # BR-151: "2,26 USD", not "2 USD"
        sell = f"{shown(price.sell_price_input)} {currency}" if price.sell_price_input else ""
        return (
            NoticeFact(label="Số phiếu", value=sheet.costsheet_no), NoticeFact(label="Phiên bản", value=f"v{sheet.version}"),
            NoticeFact(label="Mã vải", value=sheet.tcfno), NoticeFact(label="Khách hàng", value=sheet.customer_name),
            NoticeFact(label="Người lập", value=sheet.sales_name or sheet.sales_username),
            NoticeFact(label="Đơn giá bán (/m)", value=sell.strip()),
            NoticeFact(label="GP%", value=percent(sheet.result.gp_pct) if sheet.result.calculated else ""),
        )  # fmt: skip

    def _job_facts(self, job: DyeingJob) -> tuple[NoticeFact, ...]:
        result = job.result
        return (
            NoticeFact(label="Số phiếu", value=job.job_no), NoticeFact(label="Khách hàng", value=job.customer_name),
            NoticeFact(label="Số dòng", value=str(len(job.lines))),
            NoticeFact(label="Tổng giá gia công (đ)", value=money(result.total_revenue) if result.calculated else ""),
            NoticeFact(label="%GP", value=percent(result.gp_pct) if result.calculated else ""),
            NoticeFact(label="Người lập", value=job.sales_name or job.sales_username),
        )  # fmt: skip

    def costsheet_waiting(self, sheet: Costsheet) -> MailNotice:
        """E-01 + BR-205: quantity, revenue, cost by department, yarn details, price and profit (each in its own
        titled table after the main facts). BR-206 (signature) waits: AC-244 keeps E-01 unsigned."""
        label = f"{sheet.costsheet_no} v{sheet.version}"
        notice = MailNotice(email_type=EmailType.COSTSHEET_WAITING, subject=subject(f"Costsheet {label} chờ duyệt"),
                            intro=f"Costsheet {label} của {sheet.sales_name or sheet.sales_username} đang chờ anh/chị duyệt.",
                            facts=self._waiting_facts(sheet), extra_tables=self._waiting_tables(sheet),
                            link_slug=COSTSHEET_PAGE, link_params={"costsheet": sheet.id},
                            doc_type=ReviewDocType.COSTSHEET.value, doc_no=sheet.costsheet_no, version=sheet.version)  # fmt: skip
        in_usd = notice.model_copy(  # BR-207: the English part shows money in USD
            update={
                "facts": self._waiting_facts(sheet, usd=True),
                "extra_tables": self._waiting_tables(sheet, usd=True),
            }
        )
        return bilingual(notice, english_source=in_usd)

    def _waiting_tables(
        self, sheet: Costsheet, usd: bool = False
    ) -> tuple[tuple[str, tuple[dict[str, str], ...]], ...]:
        return (
            ("Chi phí từng ngành", self.costsheet_cost_rows(sheet, usd)),
            ("Chi tiết sợi", self.costsheet_yarn_rows(sheet, usd)),
            ("Giá bán và lợi nhuận", self.costsheet_price_rows(sheet, usd)),
        )

    def _waiting_facts(self, sheet: Costsheet, usd: bool = False) -> tuple[NoticeFact, ...]:
        """BR-205 (1): the main facts with the quantity, the revenue and the GP of the whole order. BR-207
        (``usd``): the selling price and the order amounts in USD, with the exchange rate of the costsheet."""
        result, qty = sheet.result, sheet.order_meters
        whole = result.calculated and qty is not None
        facts = list(self._sheet_facts(sheet))
        facts.insert(5, NoticeFact(label="Số lượng (m)", value=money(qty)))
        if not usd:
            facts.insert(
                7, NoticeFact(label="Doanh thu cả đơn (đ)", value=money(result.sell_price_vnd * qty) if whole else "")
            )
            facts.insert(8, NoticeFact(label="GP cả đơn (đ)", value=money(result.gp * qty) if whole else ""))
            return tuple(facts)
        rate = result.exchange_rate if result.calculated else ZERO
        price = sheet.price
        if price.sell_price_input and price.sell_price_currency == Currency.USD:
            sell = decimal2(price.sell_price_input)
        else:
            sell = in_usd(result.sell_price_vnd, rate) if result.calculated else ""
        facts[6] = NoticeFact(label="Đơn giá bán (/m)", value=f"{sell} USD" if sell else "")
        facts.insert(7, NoticeFact(label="Tỷ giá", value=f"{money(rate)} VND/USD" if rate else ""))
        facts.insert(8, NoticeFact(label="Doanh thu cả đơn (USD)",
                                   value=in_usd(result.sell_price_vnd * qty, rate) if whole else ""))  # fmt: skip
        facts.insert(9, NoticeFact(label="GP cả đơn (USD)", value=in_usd(result.gp * qty, rate) if whole else ""))
        return tuple(facts)

    def costsheet_cost_rows(self, sheet: Costsheet, usd: bool = False) -> tuple[dict[str, str], ...]:
        """BR-205 (2): cost of every department of the sale form: VND/m, whole order, share of the cost of goods.
        BR-207 (``usd``): USD/m and the whole order in USD."""
        result, qty = sheet.result, sheet.order_meters or ZERO
        if not result.calculated or qty <= 0:
            return ()
        form = sheet.sale_form
        lines: list[tuple[str, Decimal]] = []
        if form in (SaleForm.GREIGE, SaleForm.FINISHED):
            lines.append(("Sợi", result.yarn_total))
        if form in (SaleForm.GREIGE, SaleForm.FINISHED, SaleForm.WEAVING_JOB):
            lines.append(("Dệt (gồm Se, Hồ)", result.weaving_total))
        if form == SaleForm.DYED:
            lines.append(("Mộc mua", (sheet.greige_buy_price or ZERO) * result.greige_meters))
        if form not in NO_DYEING_FORMS:
            lines.append(("Nhuộm", result.dyeing_total))
        if form not in JOB_FORMS:
            lines.append(("Thanh lý B/C (trừ)", -result.bc_liquidation))
        lines.append(("Chi phí phát sinh", result.cogs_extra_total * qty))
        lines.append(("Giá vốn", result.cogs_vnd * qty))
        cogs, rate = result.cogs_vnd, result.exchange_rate
        if usd:
            return tuple({"Khoản": name, "USD/m": in_usd(whole / qty, rate), "Cả đơn (USD)": in_usd(whole, rate),
                          "Tỷ trọng": percent(whole / qty / cogs) if cogs else ""} for name, whole in lines)  # fmt: skip
        return tuple({"Khoản": name, "đ/m": money(whole / qty), "Cả đơn (đ)": money(whole),
                      "Tỷ trọng": percent(whole / qty / cogs) if cogs else ""} for name, whole in lines)  # fmt: skip

    def costsheet_yarn_rows(self, sheet: Costsheet, usd: bool = False) -> tuple[dict[str, str], ...]:
        """BR-205 (3): one row per yarn line (Mộc, Vải Thành Phẩm), then "Tổng"; at most 200 rows (BR-151).
        BR-207 (``usd``): price, amount and per metre in USD; the entered price as Sales typed it."""
        result, qty = sheet.result, sheet.order_meters or ZERO
        if not result.calculated or qty <= 0 or sheet.sale_form not in (SaleForm.GREIGE, SaleForm.FINISHED):
            return ()
        rate = result.exchange_rate
        price_col, amount_col, per_m_col = (
            ("Giá (USD/kg)", "Thành tiền (USD)", "USD/m") if usd else ("Giá (đ/kg)", "Thành tiền (đ)", "đ/m")
        )

        def amount_of(value: Decimal | None) -> str:
            return in_usd(value, rate) if usd else money(value)

        done = {(line.direction, line.seq): line for line in result.yarn_lines}
        rows, ratio, kg, amount = [], ZERO, ZERO, ZERO
        for n, line in enumerate(sheet.yarn_lines, start=1):
            calc = done.get((line.direction, line.seq))
            line_kg, line_amount = (calc.yarn_kg, calc.amount) if calc else (ZERO, ZERO)
            ratio, kg, amount = ratio + line.ratio, kg + line_kg, amount + line_amount
            entered = ""
            if line.price_input is not None:
                shown = decimal2(line.price_input) if line.price_currency == Currency.USD else money(line.price_input)
                entered = f"{shown} {line.price_currency.value}"
            rows.append({"STT": str(n), "Hướng": "Dọc" if line.direction == YarnDirection.WARP else "Ngang",
                         "Tên sợi": line.yarn_name, "Tỷ lệ": percent(line.ratio), "Giá nhập": entered,
                         price_col: amount_of(line.price_vnd), "Sợi cặn": percent(line.waste_rate),
                         "Thuế": percent(line.tax_rate), "Số kg": decimal2(line_kg), amount_col: amount_of(line_amount),
                         per_m_col: amount_of(line_amount / qty)})  # fmt: skip
        if not rows:
            return ()
        total = {key: "" for key in rows[0]}
        total.update({"STT": "Tổng", "Tỷ lệ": percent(ratio), "Số kg": decimal2(kg), amount_col: amount_of(amount),
                      per_m_col: amount_of(amount / qty)})  # fmt: skip
        return (*capped(rows), total)

    def costsheet_price_rows(self, sheet: Costsheet, usd: bool = False) -> tuple[dict[str, str], ...]:
        """BR-205 (4): price and profit per m in VND and in USD (rate of the costsheet, 4 decimals).
        BR-207 (``usd``): only USD/m, 2 decimals; GP% and OP% stay percentages."""
        result = sheet.result
        if not result.calculated:
            return ()
        rate = result.exchange_rate

        def row(name: str, value: Decimal) -> dict[str, str]:
            if usd:
                return {"Khoản": name, "USD/m": in_usd(value, rate)}
            per_m = f"{value / rate:,.4f}".replace(",", "#").replace(".", ",").replace("#", ".") if rate else ""
            return {"Khoản": name, "đ/m": money(value), "USD/m": per_m}

        def share(name: str, value: Decimal) -> dict[str, str]:
            if usd:
                return {"Khoản": name, "USD/m": percent(value)}
            return {"Khoản": name, "đ/m": percent(value), "USD/m": ""}

        return (row("Giá bán", result.sell_price_vnd), row("Giá vốn", result.cogs_vnd), row("GP", result.gp),
                share("GP%", result.gp_pct), row("S&A", result.sa), row("Commission", result.commission),
                row("F&I", result.freight_insurance), row("Lãi vay", result.interest_cost), row("OP", result.op),
                share("OP%", result.op_pct), row("Giá có VAT", result.price_with_vat))  # fmt: skip

    def costsheet_decided(self, sheet: Costsheet, approved: bool, by_name: str, reason: str = "") -> MailNotice:
        label = f"{sheet.costsheet_no} v{sheet.version}"
        word = "đã được duyệt" if approved else "bị trả lại"
        return bilingual(MailNotice(email_type=EmailType.COSTSHEET_DECIDED, subject=subject(f"Costsheet {label} {word}"),
                          intro=f"Costsheet {label} {word} bởi {by_name}.", facts=self._sheet_facts(sheet),
                          reason_label="Lý do trả lại", reason="" if approved else reason, link_slug=COSTSHEET_PAGE,
                          link_params={"costsheet": sheet.id}, doc_type=ReviewDocType.COSTSHEET.value,
                          doc_no=sheet.costsheet_no, version=sheet.version))  # fmt: skip

    def job_price_rows(self, job: DyeingJob) -> tuple[dict[str, str], ...]:
        """BR-192: one row per line of the job in its order (at most 200, BR-151), then "Tổng" over the whole job."""
        result = job.result
        computed = result.lines if result.calculated else []
        rows = []
        for n, line in enumerate(job.lines, start=1):
            done = computed[n - 1] if n <= len(computed) else None
            rows.append({"STT": str(n), "Mã hàng": line.item_code, "Style": line.style, "OC": line.oc_no,
                         "Số lượng (m)": money(line.quantity_m), "Giá gia công (đ/m)": money(line.job_price_vnd),
                         "Giá vốn (đ/m)": money(done.cost_per_m) if done else "",
                         "Thành tiền (đ)": money(done.revenue) if done else "",
                         "%GP": percent(done.gp_pct) if done else ""})  # fmt: skip
        quantity = sum((line.quantity_m or ZERO for line in job.lines), ZERO)
        total = {"STT": "", "Mã hàng": "Tổng", "Style": "", "OC": "", "Số lượng (m)": money(quantity),
                 "Giá gia công (đ/m)": "", "Giá vốn (đ/m)": "",
                 "Thành tiền (đ)": money(result.total_revenue) if result.calculated else "",
                 "%GP": percent(result.gp_pct) if result.calculated else ""}  # fmt: skip
        return (*capped(rows), total) if rows else ()

    def job_waiting(self, job: DyeingJob, signer_name: str = "", signer_email: str = "") -> MailNotice:
        """E-03 + BR-192 the price of every item + BR-193 signed by the submitter (with his address when saved)."""
        signature = ("Best regards / Trân trọng,", signer_name, signer_email) if signer_name else ()
        return bilingual(MailNotice(email_type=EmailType.JOB_WAITING, subject=subject(f"Phiếu gia công {job.job_no} chờ duyệt"),
                          intro=f"Phiếu gia công {job.job_no} của {job.sales_name or job.sales_username} đang chờ "
                                "anh/chị duyệt.",
                          facts=self._job_facts(job), table_title="Bảng giá chi tiết từng mã hàng",
                          table=self.job_price_rows(job), link_slug=JOB_PAGE, link_params={"job": job.id},
                          doc_type=ReviewDocType.JOB.value, doc_no=job.job_no,
                          signature=tuple(s for s in signature if s)))  # fmt: skip

    def job_decided(self, job: DyeingJob, approved: bool, by_name: str, reason: str = "") -> MailNotice:
        word = "đã được duyệt" if approved else "bị trả lại"
        return bilingual(MailNotice(email_type=EmailType.JOB_DECIDED, subject=subject(f"Phiếu gia công {job.job_no} {word}"),
                          intro=f"Phiếu gia công {job.job_no} {word} bởi {by_name}.", facts=self._job_facts(job),
                          reason_label="Lý do trả lại", reason="" if approved else reason, link_slug=JOB_PAGE,
                          link_params={"job": job.id}, doc_type=ReviewDocType.JOB.value, doc_no=job.job_no))  # fmt: skip

    def department_rejected(self, department: str, items: Sequence[tuple[ReviewItem, str]]) -> MailNotice:
        """E-05: one e-mail per creator with every row the department rejected in one action."""
        first = items[0][0]
        rows = [{"Phiếu": i.doc_no + (f" v{i.version}" if i.doc_type == ReviewDocType.COSTSHEET else ""),
                 "Dòng": str(i.line_no or ""), "Mã hàng": i.item_code, "Khách hàng": i.customer_name, "OC": i.oc_no,
                 "Lý do": reason} for i, reason in items]  # fmt: skip
        if len(items) == 1:
            label = rows[0]["Phiếu"] + (f" dòng {first.line_no}" if first.line_no else "")
            title = f"Ngành {department} từ chối {label}"
        else:
            title = f"Ngành {department} từ chối {len(items)} phiếu"
        page, params = (COSTSHEET_PAGE, {"costsheet": first.doc_id}) if first.doc_type == ReviewDocType.COSTSHEET \
            else (JOB_PAGE, {"job": first.doc_id})  # fmt: skip
        return bilingual(MailNotice(email_type=EmailType.DEPARTMENT_REJECTED, subject=subject(title),
                          intro=f"Ngành {department} đã từ chối giá anh/chị tính. Anh/chị xem lý do và sửa phiếu.",
                          table_title="Phiếu bị từ chối", table=capped(rows), link_slug=page,
                          link_params=params if len(items) == 1 else {}, doc_type=first.doc_type.value,
                          doc_no=first.doc_no if len(items) == 1 else "", reason_label="Ngành",
                          reason=department))  # fmt: skip

    def sales_requests(self, department: str, requests: Sequence[SalesRequest], by_name: str) -> MailNotice:
        """E-06: one e-mail per sales person."""
        rows = [{"Số yêu cầu": r.request_no, "Loại": r.kind.value, "OC": r.oc_no, "Mã hàng": r.item_code,
                 "Khách hàng": r.buyer, "Phiếu": r.doc_no, "Lời nhắn": r.note} for r in requests]  # fmt: skip
        title = f"Ngành {department} gửi yêu cầu {requests[0].request_no}" if len(requests) == 1 \
            else f"Ngành {department} gửi {len(requests)} yêu cầu"  # fmt: skip
        return MailNotice(email_type=EmailType.SALES_REQUEST, subject=subject(title),
                          intro=f"{by_name} (ngành {department}) gửi yêu cầu cho anh/chị.", table_title="Yêu cầu",
                          table=capped(rows), link_slug=TASKS_PAGE,
                          doc_no=requests[0].request_no if len(requests) == 1 else "")  # fmt: skip

    def _request_facts(self, request: QuoteRequest) -> tuple[NoticeFact, ...]:
        return (
            NoticeFact(label="Số yêu cầu", value=request.request_no), NoticeFact(label="Loại", value=request.kind.value),
            NoticeFact(label="Cần giá cho", value=request.target), NoticeFact(label="Mã vải", value=request.tcfno),
            NoticeFact(label="Tên SY", value=request.sy_item), NoticeFact(label="Khách hàng", value=request.customer_name),
            NoticeFact(label="Phiếu", value=request.doc_no), NoticeFact(label="Lời nhắn", value=request.sales_note),
        )  # fmt: skip

    def quote_request_new(self, request: QuoteRequest) -> MailNotice:
        return MailNotice(email_type=EmailType.QUOTE_REQUEST_NEW,
                          subject=subject(f"Yêu cầu báo giá {request.request_no} ({request.kind.value})"),
                          intro=f"{request.created_by_name or request.created_by} gửi yêu cầu báo giá mới.",
                          facts=self._request_facts(request), link_slug=REQUESTS_PAGE, doc_type="Yêu cầu báo giá",
                          doc_no=request.request_no)  # fmt: skip

    def quote_request_answered(self, request: QuoteRequest) -> MailNotice:
        done = request.status == QuoteRequestStatus.DONE
        word = "đã có giá" if done else "bị từ chối"
        facts = self._request_facts(request)
        if done and request.answer_code:
            facts = (*facts, NoticeFact(label="Mã báo giá", value=request.answer_code))
        params = {"costsheet": request.doc_id} if request.doc_id and request.doc_type == ReviewDocType.COSTSHEET \
            else {"job": request.doc_id} if request.doc_id else {}  # fmt: skip
        page = COSTSHEET_PAGE if "costsheet" in params else JOB_PAGE if params else TASKS_PAGE
        return MailNotice(email_type=EmailType.QUOTE_REQUEST_ANSWERED,
                          subject=subject(f"Yêu cầu báo giá {request.request_no} {word}"),
                          intro=f"Yêu cầu báo giá {request.request_no} của anh/chị {word}."
                                + (" Mở phiếu để lấy giá vào phiếu." if done else ""),
                          facts=facts, reason_label="Lý do từ chối", reason="" if done else request.reject_reason,
                          link_slug=page, link_params=params, doc_type="Yêu cầu báo giá",
                          doc_no=request.request_no)  # fmt: skip

    def quote_row(self, code: str, version: int, label: str, customer: str, price: Decimal | None, by: str = "",
                  reason: str = "") -> dict[str, str]:  # fmt: skip
        row = {"Mã": code, "Phiên bản": f"v{version}", "Tên SY / mã hàng": label, "Khách hàng": customer,
               "Giá (đ/m)": money(price), "Người lập": by}  # fmt: skip
        return row | {"Lý do": reason} if reason else row

    def quotes_waiting(self, rows: Sequence[dict[str, str]], by_name: str, chemical: bool) -> MailNotice:
        """E-09: one e-mail for every quote sent in one action."""
        title = f"Báo giá {rows[0]['Mã']} chờ duyệt" if len(rows) == 1 else f"{len(rows)} báo giá chờ duyệt"
        return MailNotice(email_type=EmailType.QUOTES_WAITING, subject=subject(title),
                          intro=f"{by_name} gửi báo giá chờ anh/chị duyệt.", table_title="Báo giá",
                          table=capped(rows), link_slug=CHEMICAL_QUOTES_PAGE if chemical else ITEM_QUOTES_PAGE,
                          doc_type="Báo giá", doc_no=rows[0]["Mã"] if len(rows) == 1 else "")  # fmt: skip

    def quotes_decided(self, rows: Sequence[dict[str, str]], word: str, by_name: str, chemical: bool) -> MailNotice:
        """E-10: one e-mail per creator ("đã duyệt" / "bị trả lại" / "ngưng dùng")."""
        title = f"Báo giá {rows[0]['Mã']} {word}" if len(rows) == 1 else f"{len(rows)} báo giá {word}"
        return MailNotice(email_type=EmailType.QUOTES_DECIDED, subject=subject(title),
                          intro=f"Báo giá của anh/chị {word} bởi {by_name}.", table_title="Báo giá", table=capped(rows),
                          link_slug=CHEMICAL_QUOTES_PAGE if chemical else ITEM_QUOTES_PAGE, doc_type="Báo giá",
                          doc_no=rows[0]["Mã"] if len(rows) == 1 else "")  # fmt: skip

    def price_list_new(self, version_label: str, effective: date | None, items: int, changes: int) -> MailNotice:
        """E-11 with the number of approved quotes whose price changes when recalculated (like UC-79)."""
        facts = (NoticeFact(label="Bảng đơn giá", value=version_label),
                 NoticeFact(label="Áp dụng từ", value=f"{effective:%d/%m/%Y}" if effective else ""),
                 NoticeFact(label="Số hóa chất", value=str(items)),
                 NoticeFact(label="Báo giá đã duyệt sẽ đổi giá nếu tính lại", value=str(changes)))  # fmt: skip
        return MailNotice(email_type=EmailType.PRICE_LIST_NEW, subject=subject(f"Bảng đơn giá hóa chất mới {version_label}"),
                          intro="Phòng SO vừa lưu bảng đơn giá hóa chất mới."
                                + (" Anh/chị xem và tính lại các báo giá bị đổi giá." if changes else ""),
                          facts=facts, link_slug=CHEMICAL_QUOTES_PAGE if changes else PRICES_PAGE,
                          doc_type="Bảng đơn giá hóa chất", doc_no=version_label)  # fmt: skip

    def revenue_report(self, report: RevenueReport, update_no: int) -> MailNotice:
        """BR-155: 5 totals VND and USD, the 8 items, the OCs without unit price; ``update_no`` > 0 adds
        "– cập nhật lần <n>"."""
        label = f"{report.department.value} tháng {report.month:02d}/{report.year}"
        title = f"Báo cáo doanh thu ngành {label}" + (f" – cập nhật lần {update_no}" if update_no else "")
        rate = report.report_rate or ZERO  # BR-200: the rate of the year, like the screen and F-14
        t = report.totals

        def usd(value: Decimal) -> str:
            return decimal2(value / rate) if rate else ""

        totals = [{"Chỉ tiêu": name, "VND": money(value) if name != "Sản lượng (m)" else money(value),
                   "USD": usd(value) if name != "Sản lượng (m)" else ""}
                  for name, value in (("Sản lượng (m)", t.meters), ("DT hàng công ty", t.company_revenue),
                                      ("DT nhận gia công", t.job_revenue), ("Chênh lệch GC", t.job_gp),
                                      ("Tổng doanh thu", t.grand_total))]  # fmt: skip
        items = [{"Khoản": ITEM_LABELS[f], "VND": money(getattr(t.items, f)), "USD": usd(getattr(t.items, f))}
                 for f in ITEM_FIELDS]  # fmt: skip
        items.append({"Khoản": "Tổng", "VND": money(t.items.total), "USD": usd(t.items.total)})
        missing = [{"OC": line.oc_no, "Mã hàng": line.item_code, "Khách hàng": line.customer, "Mét": money(line.meters)}
                   for line in report.lines if not line.priced]  # fmt: skip
        extra: tuple[tuple[str, tuple[dict[str, str], ...]], ...] = (("Tổng 8 khoản", tuple(items)),)
        if missing:
            extra += ((f"OC chưa có đơn giá ({len(missing)})", capped(missing)),)
        return MailNotice(email_type=EmailType.REVENUE_REPORT, subject=subject(title),
                          intro=f"{report.uploaded_by_name or report.uploaded_by} đã lưu báo cáo doanh thu ngành {label}"
                                + (f" (tỷ giá {money(rate)} đ/USD)." if rate else "."),
                          table_title="Tổng hợp", table=tuple(totals), extra_tables=extra, link_slug=REVENUE_PAGE,
                          doc_type="Báo cáo doanh thu", doc_no=self.report_key(report))  # fmt: skip

    def report_key(self, report: RevenueReport) -> str:
        return f"{report.department.value} {report.month:02d}/{report.year}"

    def morning(self, day: date, groups: Sequence[tuple[str, Sequence[dict[str, str]]]]) -> MailNotice | None:
        """BR-154: None when the user has nothing to do."""
        live = [(title, rows) for title, rows in groups if rows]
        count = sum(len(rows) for _, rows in live)
        if not count:
            return None
        summary = tuple({"Nhóm việc": title, "Số việc": str(len(rows))} for title, rows in live)
        tasks = [{"Nhóm việc": title, **row} for title, rows in live for row in rows]
        return MailNotice(email_type=EmailType.MORNING_TASKS,
                          subject=subject(f"Việc chờ bạn ngày {day:%d/%m/%Y}: {count} việc"),
                          intro=f"Hôm nay anh/chị có {count} việc chờ trong ứng dụng.", table_title="Số việc theo nhóm",
                          table=summary, extra_tables=(("Các việc", capped(tasks)),), link_label="Mở Việc chờ tôi",
                          link_slug=TASKS_PAGE)  # fmt: skip

    def morning_due(self, day: date, holidays: Iterable[date]) -> bool:
        """BR-154: Monday..Friday, not on a holiday (4.8)."""
        return day.weekday() < 5 and day not in set(holidays)

    def manual(self, title: str, intro: str, message: str, link_slug: str, doc_type: str, doc_no: str) -> MailNotice:
        return MailNotice(email_type=EmailType.MANUAL, subject=subject(title), intro=intro, message=message.strip(),
                          link_slug=link_slug, doc_type=doc_type, doc_no=doc_no)  # fmt: skip

    # ---------- users ----------
    def as_user(self, user: AppUser) -> CurrentUser:
        """The account of a user as the app sees it when he opens it (roles only), for the morning e-mail."""
        prefix = f"{FEATURE_KEY}/@"
        return CurrentUser(username=user.username, full_name=user.display_name,
                           permissions=frozenset(prefix + r for r in user.roles))  # fmt: skip


def bilingual(notice: MailNotice, english_source: MailNotice | None = None) -> MailNotice:
    """BR-180 (E-01..E-05): one e-mail in two languages - subject "<English> / <Tiếng Việt>", the English part above
    the Vietnamese one. Reasons, notes and names typed by the users are shown as they are in both parts.
    ``english_source``: what the English part translates when it differs (BR-207: E-01 money in USD)."""
    english = TranslationBusiness(AppLanguage.EN).text
    vietnamese = notice.subject.removeprefix(SUBJECT_PREFIX).strip()
    keep = {"Lý do"}  # typed by the department: never translated
    notice_vi, notice = notice, english_source or notice
    part = notice.model_copy(update={
        "intro": english(notice.intro),
        "facts": tuple(NoticeFact(label=english(f.label), value=english(f.value)) for f in notice.facts),
        "reason_label": english(notice.reason_label),
        "table_title": english(notice.table_title),
        "table": tuple({english(k): (v if k in keep else english(v)) for k, v in row.items()} for row in notice.table),
        "extra_tables": tuple((english(title), tuple({english(k): english(v) for k, v in row.items()} for row in rows))
                              for title, rows in notice.extra_tables),  # BR-205 (2026-12-22)
        "link_label": english(notice.link_label),
        "words": {w: english(w) for w in MAIL_WORDS},
    })  # fmt: skip
    return notice_vi.model_copy(update={"subject": subject(f"{english(vietnamese)} / {vietnamese}"), "english": part})
