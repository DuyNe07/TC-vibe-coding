"""Base classes for data models (``models/`` folder of every feature)."""

import hashlib
from collections.abc import Iterable
from datetime import UTC, datetime
from typing import Any, Self
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field, PrivateAttr

from backend.core.exceptions import StaleDataError


def utc_now() -> datetime:
    return datetime.now(UTC)


class BaseSchema(BaseModel):
    """Root of every pydantic class in the project. Features never inherit it directly."""

    model_config = ConfigDict(extra="forbid", validate_assignment=True, str_strip_whitespace=True)


class StoredVersion:
    """Which stored version of a row an entity was read from. Kept by ``model_copy``; a repository refuses to replace
    the row when the database holds another version by then. Never makes two entities differ (``==``)."""

    __slots__ = ("entity_id", "is_deleted", "updated_at")

    def __init__(self, entity_id: str, updated_at: str | None, is_deleted: bool) -> None:
        self.entity_id, self.updated_at, self.is_deleted = entity_id, updated_at, is_deleted

    @classmethod
    def of(cls, document: dict[str, Any]) -> "StoredVersion":
        return cls(document["id"], document.get("updated_at"), bool(document.get("is_deleted")))

    def same_as(self, updated_at: str | None, is_deleted: bool) -> bool:
        return self.updated_at == updated_at and self.is_deleted == is_deleted

    def __eq__(self, other: object) -> bool:
        return other is None or isinstance(other, StoredVersion)

    __hash__ = None  # type: ignore[assignment]


class BaseEntity(BaseSchema):
    """An object with identity (``id``) and a lifecycle, persisted by a repository.

    Put only fields and *self-contained* derived properties here (e.g. ``total = qty * price``).
    Rules involving several objects, stored data or policies belong in ``business/``.
    """

    id: str = Field(default_factory=lambda: uuid4().hex)
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)
    # Soft delete (SUPREME-RULES.md): a repository's delete() only sets these; reads skip flagged rows.
    # exclude=True keeps them out of model_dump(), so ``XxxDTO(**entity.model_dump())`` keeps working;
    # repositories store them through ``to_document()``.
    is_deleted: bool = Field(default=False, exclude=True)
    deleted_at: datetime | None = Field(default=None, exclude=True)
    deleted_by: str | None = Field(default=None, exclude=True)
    _stored_version: StoredVersion | None = PrivateAttr(default=None)  # set by SqlRepository

    def touch(self) -> None:
        """Mark the entity as modified. Repositories call it on update."""
        self.updated_at = utc_now()

    def to_document(self) -> dict[str, Any]:
        """JSON document stored by repositories. The delete flag is written only on deleted rows: a live row keeps
        exactly the format older app versions on the shared database read (no unknown keys)."""
        document = self.model_dump(mode="json")
        if self.is_deleted:
            document |= {
                "is_deleted": True,
                "deleted_at": self.deleted_at.isoformat() if self.deleted_at else None,
                "deleted_by": self.deleted_by,
            }
        return document

    def marked_deleted(self, by: str | None) -> Self:
        """A copy flagged as deleted (the stored row stays; ``restore`` clears the flag)."""
        return self.model_copy(update={"is_deleted": True, "deleted_at": utc_now(), "deleted_by": by})

    def restored(self) -> Self:
        """A copy with the delete flag cleared."""
        return self.model_copy(update={"is_deleted": False, "deleted_at": None, "deleted_by": None})


def stamp_of(rows: "Iterable[BaseEntity | None]") -> str:
    """Short mark of the stored rows a form shows (never empty, also when nothing is stored yet). The response carries it
    to the screen (``data_stamp``), the save request brings it back, ``ensure_unchanged`` compares."""
    seen = sorted(f"{row.id}@{row.updated_at.isoformat()}" for row in rows if row is not None)
    return hashlib.sha256("|".join(seen).encode()).hexdigest()[:16]


def ensure_unchanged(stamp: str, rows: "Iterable[BaseEntity | None]") -> None:
    """Raise ``StaleDataError`` when ``rows`` are not the ones the user had on screen (somebody saved in between).
    Call it before writing, in a service whose ``exclusive`` names the repositories the rows come from.
    An empty stamp (callers without a form: imports, jobs) is not checked."""
    if stamp and stamp != stamp_of(rows):
        raise StaleDataError()


class BaseValueObject(BaseSchema):
    """Immutable object defined only by its values (no id), e.g. an address or a parsed Excel row."""

    model_config = ConfigDict(frozen=True)
