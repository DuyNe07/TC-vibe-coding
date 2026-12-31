"""UC-118 Chốt nguồn chuẩn của mã vải (BR-240)."""

from backend.core.base import BaseService
from backend.features.woven_costing.business.access_business import AccessBusiness
from backend.features.woven_costing.business.standard_business import StandardBusiness
from backend.features.woven_costing.dto.standard_dto import SaveStandardSourcesRequest, SaveStandardSourcesResponse
from backend.features.woven_costing.models.standard_source import standard_of
from backend.features.woven_costing.repositories.fabric_repository import load_fabric_set
from backend.features.woven_costing.repositories.standard_repository import (
    StandardSourceRepository,
    YarnNameRepository,
)


class SaveStandardSourcesService(BaseService[SaveStandardSourcesRequest, SaveStandardSourcesResponse]):
    exclusive = (StandardSourceRepository,)

    def __init__(self, repository: StandardSourceRepository | None = None) -> None:
        self.repository = repository or StandardSourceRepository()

    def execute(self, request: SaveStandardSourcesRequest) -> SaveStandardSourcesResponse:
        access, business = AccessBusiness(), StandardBusiness()
        user = self.current_user
        access.ensure_use_case(user, "UC-118")
        who = (access.username(user), access.display_name(user))
        names = YarnNameRepository().names()
        latest = self.repository.latest()
        rows, asked = [], []
        for pick in request.picks:
            code = pick.tcfno.strip().upper()
            fabrics = load_fabric_set(code)
            ruled = standard_of(fabrics, None, names) if fabrics else None
            row = business.decide(fabrics, code, pick.source, latest.get(code), pick.seen_choice_id, ruled,
                                  request.reason, who)  # fmt: skip
            if row is None:
                continue
            rows.append(row)
            asked += [text] if (text := business.lacking(fabrics, pick.source)) else []
        if asked and not request.confirm_missing:
            return SaveStandardSourcesResponse(need_confirm=asked)
        self.repository.save_many(rows)
        self.logger.info("UC-118 %s codes decided by %s", len(rows), who[0])
        return SaveStandardSourcesResponse(saved=len(rows), message=f"Đã chốt nguồn chuẩn cho {len(rows)} mã.")
