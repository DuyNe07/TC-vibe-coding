"""UC-102 the language the logged-in user chose (4.40); none -> Tiếng Việt (BR-177)."""

from backend.core.base import BaseService, EmptyRequest
from backend.features.woven_costing.dto.language_dto import LanguageResponse
from backend.features.woven_costing.repositories.user_language_repository import UserLanguageRepository


class GetMyLanguageService(BaseService[EmptyRequest, LanguageResponse]):
    def execute(self, request: EmptyRequest) -> LanguageResponse:
        user = self.current_user
        return LanguageResponse(language=UserLanguageRepository().language_of(user.username if user else None))
