"""UC-80 Danh sách báo giá hóa chất (phase 2, 2026-12-03): the latest version of every code of a kind; Sales see the
approved version in use only (BR-138)."""

from collections import Counter
from datetime import date

from backend.core.base import BaseService
from backend.features.woven_costing.builders.quote_builders import quote_dto
from backend.features.woven_costing.business.access_business import AccessBusiness
from backend.features.woven_costing.business.chemical_price_business import ChemicalPriceBusiness
from backend.features.woven_costing.constants import TCDN_STANDARD_PREFIX
from backend.features.woven_costing.dto.quote_dto import ChemicalQuoteListRequest, ChemicalQuoteListResponse
from backend.features.woven_costing.models.access import QUOTE_STAFF, USE_CASE_ROLES
from backend.features.woven_costing.models.enums import QuoteStatus
from backend.features.woven_costing.repositories.master_repository import CustomerRepository
from backend.features.woven_costing.repositories.quote_data import norm_set_on, price_lists, quote_versions

INCOMPLETE = "Chưa đủ toa"


class ListChemicalQuotesService(BaseService[ChemicalQuoteListRequest, ChemicalQuoteListResponse]):
    def execute(self, request: ChemicalQuoteListRequest) -> ChemicalQuoteListResponse:
        access = AccessBusiness()
        user = self.current_user
        access.ensure_use_case(user, "UC-80")
        staff = access.has_any(user, QUOTE_STAFF)
        rows = []
        for versions in quote_versions().values():
            approved = [v for v in versions if v.status == QuoteStatus.APPROVED]
            quote = versions[-1] if staff else (approved[-1] if approved else None)
            if quote is None or quote.kind != request.kind or (not staff and not quote.usable):
                continue
            rows.append(quote_dto(quote, bool(approved) and quote.id == approved[-1].id))
        counts = Counter(INCOMPLETE if r.result.incomplete else r.status.value for r in rows)
        text = request.text.strip().casefold()
        customer, treatment = request.customer.strip().casefold(), request.treatment.strip().casefold()
        rows = [
            r for r in rows
            if (not text or text in f"{r.quote_code} {r.sy_item} {r.tc_item} {r.item_code} {r.color}".casefold())
            and (not customer or customer in (r.customer_name or "tất cả").casefold())
            and (not treatment or treatment in r.treatment.casefold())
            and (request.status is None or r.status == request.status)
        ]  # fmt: skip
        rows.sort(key=lambda r: r.quote_code)
        today = date.today()
        current = ChemicalPriceBusiness().effective(price_lists(), today)
        names = sorted(
            {r.name for r in (current.rows if current else [])} | {b.name for b in (current.blends if current else [])}
        )
        processes = sorted(p.code for p in norm_set_on(today).tables.tcdn_processes
                           if p.code.startswith(f"{TCDN_STANDARD_PREFIX}-"))  # fmt: skip
        return ChemicalQuoteListResponse(
            rows=rows, counts=dict(counts), staff=staff,
            can_edit=access.has_any(user, USE_CASE_ROLES["UC-76"]),
            can_approve=access.has_any(user, USE_CASE_ROLES["UC-78"]),
            can_import=access.has_any(user, USE_CASE_ROLES["UC-75"]),
            customers=sorted(c.name for c in CustomerRepository().list_all()),
            chemical_names=names, standard_processes=list(dict.fromkeys(processes)),
        )  # fmt: skip
