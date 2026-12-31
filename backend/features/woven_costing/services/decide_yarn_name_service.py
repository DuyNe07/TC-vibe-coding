"""UC-116 SO trả lời tên sợi chờ xác nhận / UC-117 bỏ ghép (BR-237)."""

from backend.core.base import BaseService
from backend.core.exceptions import NotFoundError
from backend.features.woven_costing.business.access_business import AccessBusiness
from backend.features.woven_costing.business.standard_business import StandardBusiness
from backend.features.woven_costing.dto.common_dto import MessageResponse
from backend.features.woven_costing.dto.standard_dto import DecideYarnNameRequest
from backend.features.woven_costing.models.enums import YarnNameAction
from backend.features.woven_costing.repositories.standard_repository import YarnNameRepository


class DecideYarnNameService(BaseService[DecideYarnNameRequest, MessageResponse]):
    exclusive = (YarnNameRepository,)

    def __init__(self, repository: YarnNameRepository | None = None) -> None:
        self.repository = repository or YarnNameRepository()

    def execute(self, request: DecideYarnNameRequest) -> MessageResponse:
        access = AccessBusiness()
        user = self.current_user
        access.ensure_use_case(user, "UC-116")
        pair = self.repository.get(request.pair_id)
        if pair is None:
            raise NotFoundError("Không tìm thấy cặp tên sợi.")
        who = (access.username(user), access.display_name(user))
        self.repository.update(StandardBusiness().answer(pair, request.action, request.reason, who))
        self.logger.info("UC-116 %s: %s = %s", request.action, pair.name_a, pair.name_b)
        messages = {
            YarnNameAction.ACCEPT: f"Đã ghép: {pair.name_a} = {pair.name_b}.",
            YarnNameAction.REJECT: "Đã trả lời khác sợi.",
            YarnNameAction.REMOVE: f"Đã bỏ ghép: {pair.name_a} và {pair.name_b}. Phiếu đã có không đổi.",
        }
        return MessageResponse(message=messages[request.action])
