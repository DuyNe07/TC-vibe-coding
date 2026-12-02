"""UC-51 Lấy quy trình nhuộm chuẩn theo bộ định mức (2026-11-30, BR-105): shown on the tab "Nhuộm" and "Chi tiết dòng"."""

from datetime import date

from backend.core.base import BaseService
from backend.features.woven_costing.business.norm_lookup_business import NormLookupBusiness
from backend.features.woven_costing.dto.list_dto import StandardProcessRequest, StandardProcessResponse
from backend.features.woven_costing.repositories.norm_repository import NormSetRepository


class GetStandardProcessesService(BaseService[StandardProcessRequest, StandardProcessResponse]):
    def __init__(self, norms: NormSetRepository | None = None, today: date | None = None) -> None:
        self.norms = norms or NormSetRepository()
        self.today = today or date.today()

    def execute(self, request: StandardProcessRequest) -> StandardProcessResponse:
        chosen = (
            self.norms.by_code(request.norm_set_code) if request.norm_set_code else None
        ) or self.norms.effective_on(self.today)
        if chosen is None:
            return StandardProcessResponse()
        processes = NormLookupBusiness(chosen.tables).tcdn_standard_processes()
        self.logger.info("UC-51 standard processes of norm set %s: %s materials", chosen.norm_set_code, len(processes))
        return StandardProcessResponse(processes=processes)
