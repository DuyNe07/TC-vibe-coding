"""Fix 2026-12-24: English texts of the approval screens that stayed Vietnamese (BR-177, BR-221)."""

import pytest

from backend.features.woven_costing.business.translation_business import TranslationBusiness
from backend.features.woven_costing.dto.language_dto import AppLanguage


@pytest.mark.parametrize(
    ("vietnamese", "english"),
    [
        ("Lý do: agreed with the unit head", "Reason: agreed with the unit head"),
        ("Lý do: khách hàng mới", "Reason: khách hàng mới"),  # typed by the user: as it is
        ("GP dưới ngưỡng 15% · OP dưới ngưỡng 6,4%", "GP below threshold 15% · OP below threshold 6.4%"),
    ],
)
def test_texts_of_the_low_gp_approval(vietnamese: str, english: str) -> None:
    assert TranslationBusiness(AppLanguage.EN).text(vietnamese) == english
    assert TranslationBusiness(AppLanguage.VI).text(vietnamese) == vietnamese
