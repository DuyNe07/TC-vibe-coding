"""UC-112 "Người nhận báo cáo doanh thu": the list of every department and the people to choose from (SO, BR-226)."""

from backend.core.base import BaseService, EmptyRequest, stamp_of
from backend.features.woven_costing.business.access_business import AccessBusiness
from backend.features.woven_costing.business.revenue_recipient_business import RevenueRecipientBusiness
from backend.features.woven_costing.dto.email_dto import (
    RecipientPersonDTO,
    ReportRecipientSettingDTO,
    ReportRecipientSettingsResponse,
)
from backend.features.woven_costing.models.enums import ReportDepartment
from backend.features.woven_costing.repositories.email_data import address_book
from backend.features.woven_costing.repositories.email_repository import RevenueRecipientRepository


class ListReportRecipientsService(BaseService[EmptyRequest, ReportRecipientSettingsResponse]):
    def execute(self, request: EmptyRequest) -> ReportRecipientSettingsResponse:
        business = RevenueRecipientBusiness()
        business.ensure_editor(AccessBusiness().roles(self.current_user))
        book = address_book()
        repository = RevenueRecipientRepository()
        rows = []
        for department in ReportDepartment:
            saved = repository.of(department.value)
            shown = saved or business.by_role(department.value, book)
            rows.append(ReportRecipientSettingDTO(
                department=department, configured=saved is not None, to_users=[u.lower() for u in shown.to_users],
                to_addresses=shown.to_addresses, cc_users=shown.cc_users, cc_addresses=shown.cc_addresses,
                updated_by_name=shown.updated_by_name, updated_at=saved.updated_at if saved else None,
                data_stamp=stamp_of([saved]),
            ))  # fmt: skip
        people = [RecipientPersonDTO(username=u.username.lower(), display_name=u.display_name,
                                     email=book.emails.get(u.username.lower(), "")) for u in book.users]  # fmt: skip
        known = {p.username for p in people}
        kept = dict.fromkeys(u for row in rows for u in (*row.to_users, *row.cc_users) if u not in known)
        people += [RecipientPersonDTO(username=u, display_name=book.names.get(u, u)) for u in kept]
        self.logger.info("UC-112 %s departments with their own list", sum(1 for r in rows if r.configured))
        return ReportRecipientSettingsResponse(rows=rows, people=people)
