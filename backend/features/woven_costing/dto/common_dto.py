"""Shared DTOs, the enums and the role table the pages and the manifest need."""

from backend.core.base import BaseDTO, BaseResponseDTO
from backend.features.woven_costing.models.access import ROLE_LABELS
from backend.features.woven_costing.models.enums import (
    AdjustAction,
    AdjustKind,
    CostItem,
    CostsheetAction,
    CostsheetStatus,
    Currency,
    CustomerImportResult,
    CustomerTeam,
    DiscountCondition,
    DiscountDepartment,
    DyePlant,
    ExtraCostType,
    FabricSource,
    FactorStage,
    FiberSystem,
    HistoryAction,
    HolidayAction,
    ImportResult,
    Market,
    OrderType,
    ParamGroup,
    PriceType,
    QuantityUnit,
    RoleCode,
    SaleForm,
    ShrinkageException,
    StandardStatus,
    Team,
    WarningSection,
    YarnDirection,
    YarnKind,
    YarnNameAction,
    YarnPairStatus,
)

__all__ = [
    "ROLE_LABELS",
    "AdjustAction",
    "AdjustKind",
    "CostItem",
    "CostsheetAction",
    "CostsheetStatus",
    "Currency",
    "CustomerImportResult",
    "CustomerTeam",
    "DiscountCondition",
    "DiscountDepartment",
    "DyePlant",
    "ExtraCostType",
    "FabricSource",
    "FactorStage",
    "FiberSystem",
    "HistoryAction",
    "HolidayAction",
    "ImportResult",
    "Market",
    "MessageResponse",
    "OrderType",
    "ParamGroup",
    "PriceType",
    "QuantityUnit",
    "RoleCode",
    "SaleForm",
    "ShrinkageException",
    "StandardStatus",
    "Team",
    "WarningDTO",
    "WarningSection",
    "YarnDirection",
    "YarnKind",
    "YarnNameAction",
    "YarnPairStatus",
]


class MessageResponse(BaseResponseDTO):
    message: str
    email_note: str = ""  # e-mail extension 2026-12-03: "Đã gửi email cho <n> người."
    email_warning: str = ""  # BR-152


class WarningDTO(BaseDTO):
    code: str
    message: str
    blocking: bool = False
    section: WarningSection = WarningSection.OTHER  # Screen 2 tab that shows it at its top
