"""DTOs of 2026-12-30: standard source (UC-118), yarn names (UC-115..UC-117), items to adjust (UC-119)."""

from datetime import datetime
from decimal import Decimal

from pydantic import Field

from backend.core.base import BaseDTO, BaseRequestDTO, BaseResponseDTO
from backend.features.woven_costing.dto.costsheet_dto import CostsheetInputRequest
from backend.features.woven_costing.models.enums import (
    AdjustAction,
    FabricSource,
    StandardStatus,
    YarnNameAction,
    YarnPairStatus,
)


# ---- UC-118 standard source ------------------------------------------------------------------------------------------
class StandardPickDTO(BaseDTO):
    tcfno: str
    source: FabricSource
    seen_choice_id: str = ""  # the decision shown on the screen; refused when somebody decided in between


class SaveStandardSourcesRequest(BaseRequestDTO):
    picks: list[StandardPickDTO] = Field(default_factory=list, max_length=500)
    reason: str = ""  # needed when a decision already taken changes
    confirm_missing: bool = False  # the chosen source lacks numbers the other one has


class SaveStandardSourcesResponse(BaseResponseDTO):
    saved: int = 0
    need_confirm: list[str] = Field(default_factory=list)  # nothing saved: ask again, then send confirm_missing
    message: str = ""


class SourceStatusRequest(BaseRequestDTO):
    """BR-241 c, d: the yellow strip of a costsheet."""

    costsheet_id: str


class SourceCostDTO(BaseDTO):
    source: FabricSource
    cogs_vnd: Decimal = Decimal(0)
    gp_pct: Decimal = Decimal(0)
    calculated: bool = False


class SourceStatusResponse(BaseResponseDTO):
    status: StandardStatus | None = None
    standard: FabricSource | None = None
    used: FabricSource | None = None
    decided_by_name: str = ""
    decided_at: datetime | None = None
    costs: list[SourceCostDTO] = Field(default_factory=list)  # only for a code nobody decided yet
    note: str = ""


# ---- UC-115..UC-117 yarn names ---------------------------------------------------------------------------------------
class YarnNameInputDTO(BaseDTO):
    name_a: str
    name_b: str


class SaveYarnNamesRequest(BaseRequestDTO):
    """Sales: waits for SO. SO: joined at once."""

    pairs: list[YarnNameInputDTO] = Field(default_factory=list, max_length=100)
    tcfno: str = ""
    file_name: str = ""
    confirm_different: bool = False  # BR-236: SO says it is one yarn although the counts differ


class DecideYarnNameRequest(BaseRequestDTO):
    pair_id: str
    action: YarnNameAction
    reason: str = ""


class ListYarnNamesRequest(BaseRequestDTO):
    keyword: str = ""
    status: YarnPairStatus | None = None


class YarnNameRowDTO(BaseDTO):
    id: str
    name_a: str
    name_b: str
    status: YarnPairStatus
    different_count: bool = False
    reason: str = ""
    tcfno: str = ""
    file_name: str = ""
    requested_by_name: str = ""
    requested_at: datetime | None = None
    decided_by_name: str = ""
    decided_at: datetime | None = None


class YarnNameListResponse(BaseResponseDTO):
    rows: list[YarnNameRowDTO] = Field(default_factory=list)
    message: str = ""


# ---- UC-119 items to adjust ------------------------------------------------------------------------------------------
class ResolveAdjustmentRequest(BaseRequestDTO):
    costsheet_id: str
    item_id: str
    action: AdjustAction
    line_seq: int | None = None  # USE: the yarn line of the costsheet, same direction as the item
    input: CostsheetInputRequest | None = None  # cells typed and not saved yet
    data_stamp: str = ""


class ExportFabricDifferencesRequest(BaseRequestDTO):
    """BR-238: codes whose two sources have different yarns."""

    keyword: str = ""
