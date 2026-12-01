"""4.25 / 4.26 (extension 2026-11-30): dyeing process of each article / OC given by the dyeing plant (file F-10)."""

from datetime import datetime
from enum import StrEnum

from pydantic import Field

from backend.core.base import BaseEntity, BaseValueObject
from backend.features.woven_costing.models.costsheet_input import NamedCost, TcdnOutsourcing, TcdnStageInput


class ProcessRefUpload(BaseEntity):
    """4.26 one saved F-10 file; the latest one is the one in use (older ones are kept)."""

    file_name: str
    uploaded_by: str
    row_count: int = 0
    skipped_count: int = 0
    article_count: int = 0
    oc_count: int = 0


class ProcessRefRecord(BaseValueObject):
    """One F-10 row as read from the file."""

    sheet: str = ""
    process_date: datetime | None = None
    buyer: str = ""
    oc_no: str = ""
    job_order_no: str = ""
    article: str
    color: str = ""
    color_level: str = ""
    process: str


class ProcessRefRow(BaseEntity):
    """4.25 one stored row of an upload (the fields of ``ProcessRefRecord`` + the upload)."""

    upload_id: str
    sheet: str = ""
    process_date: datetime | None = None
    buyer: str = ""
    oc_no: str = ""
    job_order_no: str = ""
    article: str
    color: str = ""
    color_level: str = ""
    process: str


class ProcessRefFileContent(BaseValueObject):
    file_name: str
    sheets: list[str] = Field(default_factory=list)
    rows: list[ProcessRefRecord] = Field(default_factory=list)
    skipped: int = 0


class ProcessReference(BaseValueObject):
    """BR-107 one process shown for an article: the latest OC / date using it and how many rows use it."""

    process: str
    oc_no: str = ""
    process_date: datetime | None = None
    count: int = 1
    matched_oc: bool = False


class StageKind(StrEnum):
    STAGE = "stage"
    FEATURE = "feature"
    OUTSOURCING = "outsourcing"
    UNKNOWN = "unknown"


class StageSuggestion(BaseValueObject):
    """BR-109 result: the three tables after adding, and what was added / left out."""

    extra_stages: list[TcdnStageInput] = Field(default_factory=list)
    special_features: list[NamedCost] = Field(default_factory=list)
    outsourcing_lines: list[TcdnOutsourcing] = Field(default_factory=list)
    added: list[str] = Field(default_factory=list)
    not_added: list[str] = Field(default_factory=list)
    over_limit: list[str] = Field(default_factory=list)


class MappedStage(BaseValueObject):
    """BR-108 one stage of a plant process with its name in the app."""

    source: str
    name: str
    kind: StageKind = StageKind.STAGE
