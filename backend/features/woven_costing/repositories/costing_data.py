"""Loads every stored table a costsheet calculation needs (one place for the costsheet services)."""

from backend.features.woven_costing.models.costing_data import CostingData
from backend.features.woven_costing.models.costsheet import Costsheet
from backend.features.woven_costing.models.costsheet_view import CostsheetView
from backend.features.woven_costing.models.enums import CostsheetStatus
from backend.features.woven_costing.models.parameter_set import ParameterValues
from backend.features.woven_costing.repositories.costsheet_repository import (
    CostsheetHistoryRepository,
    CostsheetRepository,
)
from backend.features.woven_costing.repositories.fabric_repository import load_fabric_set
from backend.features.woven_costing.repositories.master_repository import (
    CustomerFactorRepository,
    ExchangeRateRepository,
    FabricFactorRepository,
    HolidayRepository,
)
from backend.features.woven_costing.repositories.norm_repository import NormSetRepository, ParameterSetRepository
from backend.features.woven_costing.repositories.standard_repository import (
    StandardSourceRepository,
    YarnNameRepository,
    load_standard,
)


def load_costing_data(tcfno: str) -> CostingData:
    fabrics = load_fabric_set(tcfno)
    return CostingData(
        fabric=fabrics.base if fabrics else None,
        fabrics=fabrics,
        rates=ExchangeRateRepository().list_all(),
        norm_sets=NormSetRepository().list_with_seed(),
        parameter_sets=ParameterSetRepository().list_with_seed(),
        factors=[f for f in FabricFactorRepository().list_with_seed() if f.tcfno == tcfno],
        customer_factors=CustomerFactorRepository().with_names(),
        holidays=HolidayRepository().list_all(),
        standard_choice=StandardSourceRepository().current(tcfno) if fabrics and fabrics.has_both else None,
        yarn_pairs=YarnNameRepository().list_all(),
    )


def load_costsheet_view(sheet: Costsheet) -> CostsheetView:
    """Versions, history, the default parameter values of the costing date and the current fabric source."""
    params = ParameterSetRepository().effective_on(sheet.costing_date)
    fabrics = load_fabric_set(sheet.tcfno)
    return CostsheetView(
        versions=CostsheetRepository().versions(sheet.costsheet_no) or [sheet],
        history=CostsheetHistoryRepository().of_costsheet(sheet.costsheet_no),
        defaults=params.values if params else ParameterValues(),
        fabric_source=fabrics.base.source if fabrics else None,
        fabrics=fabrics,
        standard=load_standard(fabrics, sheet.sale_form),
        oc_closed_on=_oc_closed_on(sheet),
    )


def _oc_key(value: str) -> str:
    return "".join((value or "").upper().split())


def _oc_closed_on(sheet: Costsheet) -> str:
    """BR-170 c: number of another costsheet already Đã chốt đơn with the OC of an approved (not closed) one."""
    key = _oc_key(sheet.oc_no)
    if sheet.status != CostsheetStatus.DA_DUYET or not key:
        return ""
    return next((o.costsheet_no for o in CostsheetRepository().list_all()
                 if o.costsheet_no != sheet.costsheet_no and o.status == CostsheetStatus.DA_CHOT_DON
                 and _oc_key(o.oc_no) == key), "")  # fmt: skip
