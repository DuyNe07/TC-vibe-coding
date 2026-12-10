"""UC-102 language of the user (Tiếng Việt / English) and the dictionary used to show the app in English."""

from backend.core.base import BaseRequestDTO, BaseResponseDTO
from backend.features.woven_costing.models.user_language import AppLanguage

__all__ = ["AppLanguage", "LanguageResponse", "SetLanguageRequest", "TranslationsResponse"]


class SetLanguageRequest(BaseRequestDTO):
    language: AppLanguage


class LanguageResponse(BaseResponseDTO):
    language: AppLanguage = AppLanguage.VI


class TranslationsResponse(BaseResponseDTO):
    """BR-182: Vietnamese text -> English text; ``{...}`` = a value filled in at run time (same on both sides)."""

    texts: dict[str, str]
