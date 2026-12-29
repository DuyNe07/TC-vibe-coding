"""UC-102 "Tiếng Việt | English": keep the choice of the logged-in user (4.40). Only the display changes (BR-177)."""

from backend.core.base import BaseService, utc_now
from backend.features.woven_costing.dto.language_dto import LanguageResponse, SetLanguageRequest
from backend.features.woven_costing.models.user_language import UserLanguage
from backend.features.woven_costing.repositories.user_language_repository import UserLanguageRepository


class SetMyLanguageService(BaseService[SetLanguageRequest, LanguageResponse]):
    exclusive = (UserLanguageRepository,)

    def execute(self, request: SetLanguageRequest) -> LanguageResponse:
        user = self.current_user
        if user is None:  # nobody logged in: nothing to remember
            return LanguageResponse(language=request.language)
        languages = UserLanguageRepository()
        found = languages.of(user.username)
        if found is None:
            languages.add(UserLanguage(username=user.username, language=request.language, updated_at=utc_now()))
        elif found.language != request.language:
            languages.update(found.model_copy(update={"language": request.language, "updated_at": utc_now()}))
        self.logger.info("UC-102 %s chose %s", user.username, request.language.value)
        return LanguageResponse(language=request.language)
