"""UC-117 Danh sách tên sợi tương đương."""

from backend.core.base import BaseService
from backend.features.woven_costing.builders.standard_builders import yarn_name_row
from backend.features.woven_costing.dto.standard_dto import ListYarnNamesRequest, YarnNameListResponse
from backend.features.woven_costing.models.yarn_names import yarn_key
from backend.features.woven_costing.repositories.standard_repository import YarnNameRepository


class ListYarnNamesService(BaseService[ListYarnNamesRequest, YarnNameListResponse]):
    def execute(self, request: ListYarnNamesRequest) -> YarnNameListResponse:
        wanted = yarn_key(request.keyword)
        pairs = [p for p in YarnNameRepository().list_all()
                 if (request.status is None or p.status == request.status)
                 and (not wanted or wanted in yarn_key(p.name_a) or wanted in yarn_key(p.name_b))]  # fmt: skip
        pairs.sort(key=lambda p: p.updated_at, reverse=True)
        self.logger.info("UC-117 %s yarn name pairs", len(pairs))
        return YarnNameListResponse(rows=[yarn_name_row(p) for p in pairs])
