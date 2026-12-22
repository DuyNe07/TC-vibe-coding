"""Screen 6 (extension 2026-12-21, BR-200): the report rates of the years, latest first (2026 = 24.200 at the start)."""

from backend.core.base import BaseService, EmptyRequest
from backend.features.woven_costing.dto.master_dto import ReportRateDTO, ReportRateListResponse
from backend.features.woven_costing.repositories.master_repository import ReportExchangeRateRepository


class ListReportRatesService(BaseService[EmptyRequest, ReportRateListResponse]):
    def execute(self, request: EmptyRequest) -> ReportRateListResponse:
        rates = ReportExchangeRateRepository().list_with_seed()
        self.logger.info("Report rates: %s years", len(rates))
        return ReportRateListResponse(rows=[ReportRateDTO(year=r.year, rate=r.rate, updated_by=r.updated_by,
                                                          updated_at=r.updated_at) for r in rates])  # fmt: skip
