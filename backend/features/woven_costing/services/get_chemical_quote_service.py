"""UC-80 Xem 1 dòng báo giá hóa chất: lớp keo / toa, lịch sử phiên bản, nút theo quyền (phase 2, 2026-12-03)."""

from backend.core.base import BaseService
from backend.features.woven_costing.builders.quote_builders import ChemicalQuoteResponseBuilder
from backend.features.woven_costing.business.access_business import AccessBusiness
from backend.features.woven_costing.business.chemical_quote_business import ChemicalQuoteBusiness
from backend.features.woven_costing.dto.quote_dto import ChemicalQuoteResponse, GetQuoteRequest
from backend.features.woven_costing.exceptions import CostsheetNotFoundError
from backend.features.woven_costing.models.access import QUOTE_STAFF, USE_CASE_ROLES
from backend.features.woven_costing.repositories.quote_data import quote_versions
from backend.features.woven_costing.repositories.quote_repository import ChemicalQuoteRepository


class GetChemicalQuoteService(BaseService[GetQuoteRequest, ChemicalQuoteResponse]):
    def execute(self, request: GetQuoteRequest) -> ChemicalQuoteResponse:
        access = AccessBusiness()
        user = self.current_user
        access.ensure_use_case(user, "UC-80")
        repository = ChemicalQuoteRepository()
        quote = repository.get(request.quote_id)
        if quote is None or (not access.has_any(user, QUOTE_STAFF) and not quote.usable):
            raise CostsheetNotFoundError("Không tìm thấy báo giá hóa chất.")
        versions = repository.versions(quote.quote_code)
        latest = versions[-1].id == quote.id if versions else True
        can_edit = access.has_any(user, USE_CASE_ROLES["UC-76"])
        business = ChemicalQuoteBusiness()
        actions = business.actions(quote.status, latest, can_edit, access.has_any(user, USE_CASE_ROLES["UC-78"]))
        warnings = list(quote.result.errors)
        duplicate = business.duplicate_of(quote, [v[-1] for v in quote_versions().values()])
        if duplicate:
            warnings.append(f"Đã có {duplicate} cùng tên SY, khách hàng, gia công, quy trình.")
        return ChemicalQuoteResponseBuilder(quote, versions if access.has_any(user, QUOTE_STAFF) else [quote], actions,
                                            can_edit and latest, warnings).build()  # fmt: skip
