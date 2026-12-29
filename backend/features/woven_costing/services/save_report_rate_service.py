"""UC-106 Nhập tỷ giá báo cáo ngành theo năm (extension 2026-12-21, BR-200, table 4.41)."""

from backend.core.base import BaseService
from backend.features.woven_costing.business.access_business import AccessBusiness
from backend.features.woven_costing.business.master_business import MasterBusiness
from backend.features.woven_costing.dto.common_dto import MessageResponse
from backend.features.woven_costing.dto.master_dto import SaveReportRateRequest
from backend.features.woven_costing.models.master import ReportExchangeRate
from backend.features.woven_costing.repositories.master_repository import ReportExchangeRateRepository


class SaveReportRateService(BaseService[SaveReportRateRequest, MessageResponse]):
    exclusive = (ReportExchangeRateRepository,)

    def __init__(self, repository: ReportExchangeRateRepository | None = None) -> None:
        self.repository = repository or ReportExchangeRateRepository()

    def execute(self, request: SaveReportRateRequest) -> MessageResponse:
        access = AccessBusiness()
        access.ensure_use_case(self.current_user, "UC-106")
        MasterBusiness().ensure_rate(request.rate)  # "Tỷ giá phải lớn hơn 0."
        user = access.display_name(self.current_user)
        stored = self.repository.for_year(request.year)
        if stored is None:
            self.repository.add(ReportExchangeRate(year=request.year, rate=request.rate, updated_by=user))
        else:
            self.repository.update(stored.model_copy(update={"rate": request.rate, "updated_by": user}))
        self.logger.info("UC-106 report rate %s = %s (new=%s)", request.year, request.rate, stored is None)
        rate = f"{request.rate:,.0f}".replace(",", ".")
        return MessageResponse(message=f"Đã lưu tỷ giá báo cáo ngành năm {request.year}: {rate}.")
