"""UC-74 SO sửa "Hóa chất pha" của bảng đơn giá đang xem (phase 2, 2026-12-03, 4.32b)."""

from backend.core.base import BaseService, ensure_unchanged
from backend.features.woven_costing.builders.quote_builders import blends_from_dto
from backend.features.woven_costing.business.access_business import AccessBusiness
from backend.features.woven_costing.dto.common_dto import MessageResponse
from backend.features.woven_costing.dto.quote_dto import SaveBlendsRequest
from backend.features.woven_costing.exceptions import CostsheetNotFoundError
from backend.features.woven_costing.repositories.quote_repository import ChemicalPriceListRepository


class SaveChemicalBlendsService(BaseService[SaveBlendsRequest, MessageResponse]):
    exclusive = (ChemicalPriceListRepository,)

    def execute(self, request: SaveBlendsRequest) -> MessageResponse:
        AccessBusiness().ensure_use_case(self.current_user, "UC-73")
        repository = ChemicalPriceListRepository()
        price_list = repository.get(request.price_list_id)
        if price_list is None:
            raise CostsheetNotFoundError("Không tìm thấy bảng đơn giá hóa chất.")
        ensure_unchanged(request.data_stamp, [price_list])
        blends = blends_from_dto(request.blends)
        repository.update(price_list.model_copy(update={"blends": blends}))
        self.logger.info("UC-74 blends of %s saved (%s)", price_list.price_list_code, len(blends))
        return MessageResponse(message=f"Đã lưu {len(blends)} hóa chất pha của bảng {price_list.price_list_code}.")
