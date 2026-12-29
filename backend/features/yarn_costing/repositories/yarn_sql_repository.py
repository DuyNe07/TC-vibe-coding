"""Database storage of the feature, importing the data of the previous app once (BR-61, section 5.6).

Each repository is one table ``xuan2894__yarn_costing__<name>``. While its table is empty, the first read imports the JSON file
the previous app kept in ``data/yarn_costing/<legacy_file>`` (old formats converted by ``_convert``); the file is then
renamed ``<name>.imported`` so it is never imported twice. No file -> the seed rows (``_seed``), if any.
A broken file raises ``DataFileError`` naming it so Phòng SO can copy it again; other tables keep working.
"""

import json
from pathlib import Path
from typing import Any, ClassVar, TypeVar

from backend.core.base import BaseEntity, SqlRepository, exclusive_on
from backend.core.config import get_settings
from backend.core.logger import get_logger
from backend.features.yarn_costing.constants import DATA_FILE_UNREADABLE_MESSAGE
from backend.features.yarn_costing.exceptions import DataFileError

TEntity = TypeVar("TEntity", bound=BaseEntity)
FEATURE_KEY = "yarn_costing"


class YarnSqlRepository(SqlRepository[TEntity]):
    legacy_file: ClassVar[str] = ""  # file name used by the previous app, e.g. "yarns.json"

    # ponytail: an emptied table is re-seeded on next read
    def _load(self) -> dict[str, TEntity]:
        items = super()._load()
        if items or not (self._has_legacy_file() or self._seed()):
            return items
        with exclusive_on(type(self)):  # the replicas start together: one of them writes the first rows
            if not super()._load() and not self._import_legacy_file():
                self.save_many(self._seed())
            return super()._load()

    def store(self, loaded: list[TEntity], changed: list[TEntity]) -> None:
        """Save the entities changed by a use case (``loaded`` = the list read earlier, kept for call-site clarity)."""
        if changed:
            self.save_many(changed)

    # ---- hooks ----
    def _convert(self, raw: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """Convert rows stored by the previous version to the current model (default: unchanged)."""
        return raw

    def _seed(self) -> list[TEntity]:
        """Rows created when there is no data at all (default: none)."""
        return []

    def _legacy_path(self) -> Path:
        return get_settings().data_dir / FEATURE_KEY / self.legacy_file

    def _has_legacy_file(self) -> bool:
        return bool(self.legacy_file) and self._legacy_path().exists()

    def _import_legacy_file(self) -> list[TEntity]:
        if not self._has_legacy_file():
            return []
        path = self._legacy_path()
        try:
            raw = json.loads(path.read_text(encoding="utf-8") or "[]")
            items = [self.entity_type.model_validate(item) for item in self._convert(raw)]
        except (ValueError, TypeError, KeyError, AttributeError, UnicodeDecodeError) as exc:
            raise DataFileError(DATA_FILE_UNREADABLE_MESSAGE.format(file_name=self.legacy_file)) from exc
        self.save_many(items)  # type: ignore[arg-type]
        path.replace(path.with_name(path.name + ".imported"))
        get_logger(__name__).info("Imported %s rows of %s into the database", len(items), path.name)
        return items  # type: ignore[return-value]
