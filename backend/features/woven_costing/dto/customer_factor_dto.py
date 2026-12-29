"""DTOs of the factors of a customer (UC-111, 4.7a, 2026-12-25) and of the ones used by a costsheet (BR-224)."""

from datetime import date
from decimal import Decimal

from pydantic import Field

from backend.core.base import BaseDTO, BaseRequestDTO, BaseResponseDTO
from backend.features.woven_costing.models.enums import CostItem, FactorStage, SaleForm


class CustomerFactorLineDTO(BaseDTO):
    stage: FactorStage
    cost_item: CostItem
    multiplier: Decimal = Decimal(1)
    addition: Decimal = Decimal(0)
    size_materials: list[str] = Field(default_factory=list)  # Mắc Hồ only; empty = every size material
    max_ends: int | None = Field(default=None, gt=0)  # Mắc Hồ only; empty = any number of warp ends


class SaveCustomerFactorsRequest(BaseRequestDTO):
    id: str | None = None
    customer_id: str = ""
    sale_forms: list[SaleForm] = Field(default_factory=list)
    effective_from: date
    lines: list[CustomerFactorLineDTO] = Field(default_factory=list)
    active: bool = True
    note: str = Field(default="", max_length=300)
    data_stamp: str = ""  # stored version the form was opened with; refused when somebody else saved in between


class CustomerFactorTableDTO(BaseDTO):
    id: str
    customer_id: str
    customer_name: str
    sale_forms: list[SaleForm]
    effective_from: date
    lines: list[CustomerFactorLineDTO]
    active: bool
    note: str = ""
    data_stamp: str = ""  # goes back with the save request


class FactorCustomerDTO(BaseDTO):
    id: str
    name: str


class CustomerFactorListResponse(BaseResponseDTO):
    rows: list[CustomerFactorTableDTO] = Field(default_factory=list)
    customers: list[FactorCustomerDTO] = Field(default_factory=list)  # customers in use (choices of the dialog)
    size_materials: list[str] = Field(default_factory=list)  # 4.5.4 of the norm set in force


class AppliedCustomerFactorsDTO(BaseDTO):
    customer_name: str
    effective_from: date
    lines: list[CustomerFactorLineDTO] = Field(default_factory=list)
