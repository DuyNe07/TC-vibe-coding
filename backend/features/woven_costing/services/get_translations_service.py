"""BR-182 the approved Vietnamese -> English dictionary, for the screens of a user who chose English."""

from backend.core.base import BaseService, EmptyRequest
from backend.features.woven_costing.business.translation_texts import EN_TEXTS
from backend.features.woven_costing.dto.language_dto import TranslationsResponse


class GetTranslationsService(BaseService[EmptyRequest, TranslationsResponse]):
    def execute(self, request: EmptyRequest) -> TranslationsResponse:
        self.logger.info("BR-182 dictionary: %s texts", len(EN_TEXTS))
        return TranslationsResponse(texts=dict(EN_TEXTS))
