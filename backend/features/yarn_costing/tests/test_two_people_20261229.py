"""Fix 2026-12-29: two people open the same declaration table or month; who saves last is told."""

from decimal import Decimal

import pytest

from backend.core.exceptions import StaleDataError
from backend.features.yarn_costing.dto.material_dto import (
    GetMaterialSetupRequest,
    GetMonthlySettingRequest,
    SaveMonthlySettingRequest,
    SavePriceGroupRequest,
    SaveSuffixRulesRequest,
)
from backend.features.yarn_costing.dto.reference_dto import GetReferenceDataRequest
from backend.features.yarn_costing.models.enums import FactoryCode, PriceGroupKind
from backend.features.yarn_costing.services.get_material_setup_service import GetMaterialSetupService
from backend.features.yarn_costing.services.get_monthly_setting_service import GetMonthlySettingService
from backend.features.yarn_costing.services.get_reference_data_service import GetReferenceDataService
from backend.features.yarn_costing.services.save_monthly_setting_service import SaveMonthlySettingService
from backend.features.yarn_costing.services.save_price_group_service import SavePriceGroupService
from backend.features.yarn_costing.services.save_suffix_rules_service import SaveSuffixRulesService
from backend.features.yarn_costing.tests.helpers import acting_as, user_with

PERIOD = "2026-11"


def _month(note: str, stamp: str) -> SaveMonthlySettingRequest:
    return SaveMonthlySettingRequest(
        period=PERIOD, norm_factor=Decimal(1), default_fi=Decimal("0.03"), cotton_plan_note=note, data_stamp=stamp
    )


def test_a_month_a_group_and_a_table() -> None:
    with acting_as(user_with("SO")):
        month = GetMonthlySettingService().handle(GetMonthlySettingRequest(period=PERIOD))
        assert not month.saved  # both opened a month nobody had saved yet
        SaveMonthlySettingService().handle(_month("người 1", month.data_stamp))
        with pytest.raises(StaleDataError):
            SaveMonthlySettingService().handle(_month("người 2", month.data_stamp))
        month = GetMonthlySettingService().handle(GetMonthlySettingRequest(period=PERIOD))
        assert month.cotton_plan_note == "người 1"
        SaveMonthlySettingService().handle(_month("sau khi tải lại", month.data_stamp))

        SavePriceGroupService().handle(SavePriceGroupRequest(name="Xơ A", kind=PriceGroupKind.XO))
        setup = GetMaterialSetupService().handle(GetMaterialSetupRequest())
        group = setup.groups[0]
        edit = {"group_id": group.id, "kind": group.kind, "data_stamp": group.data_stamp}
        SavePriceGroupService().handle(SavePriceGroupRequest(name="Xơ B", **edit))
        with pytest.raises(StaleDataError):
            SavePriceGroupService().handle(SavePriceGroupRequest(name="Xơ C", **edit))

        left = setup.suffix_rules[1:]
        SaveSuffixRulesService().handle(SaveSuffixRulesRequest(rows=left, data_stamp=setup.suffix_stamp))
        with pytest.raises(StaleDataError):
            SaveSuffixRulesService().handle(
                SaveSuffixRulesRequest(rows=setup.suffix_rules, data_stamp=setup.suffix_stamp)
            )


def test_the_reference_data_carries_one_stamp_per_table() -> None:
    read = GetReferenceDataService()
    stamps = read.handle(GetReferenceDataRequest(factory_code=FactoryCode.S1)).data_stamps
    assert set(stamps) == {"stages", "packaging", "recovery", "routes", "settings"} and all(stamps.values())
    assert read.handle(GetReferenceDataRequest(factory_code=FactoryCode.S1)).data_stamps == stamps
