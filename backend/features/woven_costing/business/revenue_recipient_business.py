"""Who receives the revenue report of a department (extension 2026-12-28): the list kept by Phòng SO (BR-226, BR-228),
the people the sender may leave out each time (BR-227), "BẢN NHÁP" / "BẢN CHÍNH THỨC" (BR-229). Pure: the services load
the users and the stored list and send through ``repositories.email_data``."""

from collections.abc import Iterable, Sequence

from backend.core.base import BaseBusiness, BaseBusinessRule
from backend.features.woven_costing.business.email_business import REPORT_ROLES, EmailBusiness, money, subject
from backend.features.woven_costing.models.checks import Check
from backend.features.woven_costing.models.email import (
    SUBJECT_PREFIX,
    AddressBook,
    EmailType,
    MailNotice,
    Outgoing,
    ReportRecipient,
    RevenueRecipients,
)
from backend.features.woven_costing.models.enums import RoleCode
from backend.features.woven_costing.models.revenue_report import RevenueReport

NO_ADDRESS = "chưa có email"
SWITCHED_OFF = "đã tắt loại email này"
NO_ACCOUNT = "tài khoản không còn dùng"
DRAFT, OFFICIAL = "BẢN NHÁP", "BẢN CHÍNH THỨC"
DRAFT_NOTE = "Đây là bản nháp, số liệu còn có thể thay đổi."


class RecipientChosenRule(BaseBusinessRule[Check]):
    code = "BR-227"
    message = "Vui lòng chọn ít nhất 1 người nhận, hoặc bấm nút không gửi email."

    def is_satisfied_by(self, target: Check) -> bool:
        return target.ok


class RecipientListChangedRule(BaseBusinessRule[Check]):
    code = "BR-227"
    message = "Danh sách người nhận vừa thay đổi. Vui lòng mở lại và kiểm tra."

    def is_satisfied_by(self, target: Check) -> bool:
        return target.ok


class RecipientSettingRoleRule(BaseBusinessRule[Check]):
    code = "BR-228"
    message = "Chỉ Phòng SO được sửa danh sách người nhận báo cáo doanh thu."

    def is_satisfied_by(self, target: Check) -> bool:
        return target.ok


def _unique(values: Iterable[str]) -> list[str]:
    """Trimmed, lower case, each one once, in the order given."""
    return list(dict.fromkeys(v.strip().lower() for v in values if v.strip()))


class RevenueRecipientBusiness(BaseBusiness[Check]):
    def __init__(self) -> None:
        self.emails = EmailBusiness()

    def rules(self) -> Sequence[BaseBusinessRule[Check]]:
        return (RecipientChosenRule(), RecipientListChangedRule(), RecipientSettingRoleRule())

    # ---------- the list of a department (BR-226, BR-228) ----------
    def ensure_editor(self, roles: frozenset[str]) -> None:
        RecipientSettingRoleRule().check(Check(ok=RoleCode.SO.value in roles))

    def by_role(self, department: str, book: AddressBook) -> RevenueRecipients:
        """BR-155: the people of the department, the heads of the unit and SO."""
        roles = (REPORT_ROLES[department], RoleCode.TRUONG_DON_VI.value, RoleCode.SO.value)
        return RevenueRecipients(department=department, to_users=self.emails.holders(book, roles))

    def cleaned(self, draft: RevenueRecipients) -> RevenueRecipients:
        """BR-226: each person / address once (Người nhận wins over CC), 1..100 in total, addresses well formed."""
        to_users, to_addresses = _unique(draft.to_users), _unique(draft.to_addresses)
        cc_users = [u for u in _unique(draft.cc_users) if u not in to_users]
        cc_addresses = [a for a in _unique(draft.cc_addresses) if a not in to_addresses]
        for address in (*to_addresses, *cc_addresses):
            self.emails.clean_email(address)
        self.emails.ensure_recipients(len(to_users) + len(to_addresses), len(cc_users) + len(cc_addresses))
        return draft.model_copy(update={"to_users": to_users, "to_addresses": to_addresses, "cc_users": cc_users,
                                        "cc_addresses": cc_addresses})  # fmt: skip

    # ---------- the window before sending (BR-227) ----------
    def lines(self, department: str, saved: RevenueRecipients | None, book: AddressBook, me: str,
              my_name: str) -> list[ReportRecipient]:  # fmt: skip
        """The sender first, then Người nhận, then CC. Two accounts with the same address are one line."""
        source = saved or self.by_role(department, book)
        mine = book.emails.get(me.lower(), "")
        own: ReportRecipient | None = None
        found: list[ReportRecipient] = []
        seen: set[str] = set()
        for cc, users, addresses in ((False, source.to_users, source.to_addresses),
                                     (True, source.cc_users, source.cc_addresses)):  # fmt: skip
            for line in (*(self._user_line(u, book, cc) for u in users),
                         *(ReportRecipient(key=f"a:{a}", name=a, email=a, cc=cc) for a in addresses)):  # fmt: skip
                address = line.email.lower()
                if line.key == f"u:{me.lower()}" or (mine and address == mine.lower()):
                    own = own or line
                    continue
                if address and address in seen:
                    continue
                seen.add(address)
                found.append(line)
        # the list by role never ticks the sender (BR-149); a list kept by SO ticks him when he is in it
        me_line = ReportRecipient(
            key=f"u:{me.lower()}", name=my_name or me, email=mine, cc=own.cc if own and saved else False, me=True,
            checked=bool(mine and own and saved), note="" if mine else NO_ADDRESS,
        )  # fmt: skip
        return [me_line, *found]

    def _user_line(self, username: str, book: AddressBook, cc: bool) -> ReportRecipient:
        key = username.strip().lower()
        address = book.emails.get(key, "")
        note = ""
        if key not in {u.username.lower() for u in book.users}:
            note = NO_ACCOUNT
        elif not address:
            note = NO_ADDRESS
        elif (key, EmailType.REVENUE_REPORT.value) in book.disabled:
            note = SWITCHED_OFF
        return ReportRecipient(key=f"u:{key}", name=book.names.get(key, username), email=address, cc=cc,
                               checked=not note, note=note)  # fmt: skip

    def chosen(self, lines: Sequence[ReportRecipient], keys: Sequence[str] | None) -> list[ReportRecipient]:
        """The people to send to: ``None`` = the lines ticked by default, [] = no e-mail. Never someone outside the
        window; at least one Người nhận (the sender alone always counts as one)."""
        if keys is None:
            return [x for x in lines if x.checked]
        wanted = _unique(keys)
        open_lines = {x.key.lower(): x for x in lines if not x.note}
        RecipientListChangedRule().check(Check(ok=all(k in open_lines for k in wanted)))
        picked = [x for x in lines if x.key.lower() in wanted]
        if len(picked) == 1 and picked[0].me:
            return [picked[0].model_copy(update={"cc": False})]
        RecipientChosenRule().check(Check(ok=not picked or any(not x.cc for x in picked)))
        return picked

    def outgoing(self, notice: MailNotice, lines: Sequence[ReportRecipient], picked: Sequence[ReportRecipient],
                 actor: str, actor_name: str, reference: dict[str, str]) -> Outgoing:  # fmt: skip
        to = [x for x in picked if not x.cc]
        cc = [x for x in picked if x.cc]
        return Outgoing(
            notice=notice, to=tuple(x.email for x in to), to_names=tuple(x.name for x in to),
            cc=tuple(x.email for x in cc), skipped=tuple(f"{x.name} ({x.note})" for x in lines if x.note and not x.me),
            to_users=tuple(x.key[2:] for x in to if x.key.startswith("u:")), sent_by=actor, sent_by_name=actor_name,
            attachment_kind="F-14", attachment_ref=reference,
        )  # fmt: skip

    # ---------- what the e-mail says (BR-229) ----------
    def draft(self, notice: MailNotice) -> MailNotice:
        return notice.model_copy(
            update={"subject": self._marked(notice, DRAFT), "intro": f"{notice.intro} {DRAFT_NOTE}"}
        )

    def official(self, notice: MailNotice, report: RevenueReport) -> MailNotice:
        label = f"{report.department.value} tháng {report.month:02d}/{report.year}"
        who = report.locked_by_name or report.locked_by
        rate = f" (tỷ giá {money(report.report_rate)} đ/USD)" if report.report_rate else ""
        return notice.model_copy(update={"subject": self._marked(notice, OFFICIAL),
                                         "intro": f"{who} đã chốt báo cáo doanh thu ngành {label}{rate}."})  # fmt: skip

    def _marked(self, notice: MailNotice, mark: str) -> str:
        return subject(f"{mark} – {notice.subject.removeprefix(SUBJECT_PREFIX).strip()}")
