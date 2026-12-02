"""Text and date rules: BR-04 (no future date), BR-12 (English only), BR-18 (reason required)."""

import unicodedata

from backend.core.base import BaseBusinessRule
from backend.features.daily_production_report.constants import MAX_REASON_LENGTH
from backend.features.daily_production_report.models.field_value import DateCheck

VIETNAMESE_EXTRA = frozenset("đĐ")


def has_vietnamese_letters(text: str) -> bool:
    """True when the text contains a Vietnamese letter with a diacritic (ă â đ ê ô ơ ư or a tone mark)."""
    for char in text:
        if char in VIETNAMESE_EXTRA:
            return True
        if char.isalpha() and not char.isascii():
            decomposed = unicodedata.normalize("NFD", char)
            if decomposed[0].isascii() and len(decomposed) > 1:
                return True
    return False


class FutureDateRule(BaseBusinessRule[DateCheck]):
    code = "BR-04"
    message = "Không gửi số cho ngày trong tương lai."
    field = "report_date"

    def is_satisfied_by(self, target: DateCheck) -> bool:
        return target.report_date <= target.today


class EnglishTextRule(BaseBusinessRule[str]):
    code = "BR-12"
    message = "Ghi chú phải viết bằng tiếng Anh, không dùng chữ có dấu tiếng Việt."
    field = "note"

    def is_satisfied_by(self, target: str) -> bool:
        return not has_vietnamese_letters(target)


class ReasonRule(BaseBusinessRule[str]):
    code = "BR-18"
    message = "Vui lòng nhập lý do."
    field = "reason"

    def is_satisfied_by(self, target: str) -> bool:
        return 0 < len(target.strip()) <= MAX_REASON_LENGTH
