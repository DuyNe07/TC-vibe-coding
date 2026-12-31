"""Stored data a (re)calculation needs: fabric, exchange rates, norm / parameter sets, fabric / customer factors,
holidays."""

from pydantic import Field

from backend.core.base import BaseValueObject
from backend.features.woven_costing.models.enums import SaleForm
from backend.features.woven_costing.models.fabric import Fabric
from backend.features.woven_costing.models.fabric_source import FabricSet
from backend.features.woven_costing.models.master import (
    ExchangeRate,
    FabricFactor,
    Holiday,
    NamedCustomerFactors,
)
from backend.features.woven_costing.models.norm_set import NormSet
from backend.features.woven_costing.models.parameter_set import ParameterSet
from backend.features.woven_costing.models.standard_source import StandardChoice, StandardSource, standard_of
from backend.features.woven_costing.models.yarn_names import YarnNamePair, YarnNames


class CostingData(BaseValueObject):
    fabric: Fabric | None = None  # the 4.1 row of the code
    fabrics: FabricSet | None = None  # 4.1a (2026-12-30): the same code in each source
    rates: list[ExchangeRate] = Field(default_factory=list)
    norm_sets: list[NormSet] = Field(default_factory=list)
    parameter_sets: list[ParameterSet] = Field(default_factory=list)
    factors: list[FabricFactor] = Field(default_factory=list)
    customer_factors: list[NamedCustomerFactors] = Field(default_factory=list)  # 4.7a (2026-12-25)
    holidays: list[Holiday] = Field(default_factory=list)
    standard_choice: StandardChoice | None = None  # 4.44 (2026-12-30): what SO / PD decided for the code
    yarn_pairs: list[YarnNamePair] = Field(default_factory=list)  # 4.43, every status

    @property
    def yarn_names(self) -> YarnNames:
        return YarnNames.of(self.yarn_pairs)

    def standard(self, sale_form: SaleForm | None) -> StandardSource | None:
        """BR-239, BR-240."""
        if self.fabrics is None:
            return None
        return standard_of(self.fabrics, self.standard_choice, self.yarn_names, sale_form)
