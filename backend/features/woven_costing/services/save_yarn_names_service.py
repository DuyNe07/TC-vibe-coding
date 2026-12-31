"""UC-115 Gửi SO xác nhận tên sợi / UC-117 SO thêm cặp tên (BR-235..BR-237)."""

from backend.core.base import BaseService
from backend.features.woven_costing.business.access_business import AccessBusiness
from backend.features.woven_costing.business.standard_business import StandardBusiness
from backend.features.woven_costing.dto.common_dto import MessageResponse
from backend.features.woven_costing.dto.standard_dto import SaveYarnNamesRequest
from backend.features.woven_costing.repositories.standard_repository import YarnNameRepository


class SaveYarnNamesService(BaseService[SaveYarnNamesRequest, MessageResponse]):
    exclusive = (YarnNameRepository,)

    def __init__(self, repository: YarnNameRepository | None = None) -> None:
        self.repository = repository or YarnNameRepository()

    def execute(self, request: SaveYarnNamesRequest) -> MessageResponse:
        access, business = AccessBusiness(), StandardBusiness()
        user = self.current_user
        access.ensure_use_case(user, "UC-115")
        is_so = access.is_so(user)
        who = (access.username(user), access.display_name(user))
        stored = self.repository.list_all()
        rows = []
        for pair in request.pairs:
            row = business.new_pair(pair.name_a, pair.name_b, stored + rows, is_so=is_so,
                                    confirmed=request.confirm_different, tcfno=request.tcfno,
                                    file_name=request.file_name, who=who)  # fmt: skip
            if row is not None:
                rows.append(row)
        self.repository.save_many(rows)
        self.logger.info("UC-115 %s yarn name pairs saved (SO=%s)", len(rows), is_so)
        if is_so:
            return MessageResponse(message=f"Đã ghép {len(rows)} cặp tên sợi.")
        if not rows:
            return MessageResponse(message="Các cặp này đã gửi trước đó, đang chờ SO xác nhận.")
        return MessageResponse(message=f"Đã gửi SO xác nhận {len(rows)} cặp tên sợi.")
