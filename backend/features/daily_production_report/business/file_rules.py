"""File rule BR-70: Excel only, at most 10 MB (the 400-rows limit is checked while reading)."""

from backend.core.base import BaseBusinessRule, UploadedFileDTO
from backend.features.daily_production_report.constants import ALLOWED_EXTENSIONS, MAX_FILE_MB

FILE_MESSAGE = "File phải là Excel (.xlsx, .xls), tối đa 10 MB và 400 dòng mỗi sheet."


class ExcelFileRule(BaseBusinessRule[UploadedFileDTO]):
    code = "BR-70"
    message = FILE_MESSAGE
    field = "file"

    def is_satisfied_by(self, target: UploadedFileDTO) -> bool:
        return target.extension in ALLOWED_EXTENSIONS and bool(target.content) and target.size_mb <= MAX_FILE_MB
