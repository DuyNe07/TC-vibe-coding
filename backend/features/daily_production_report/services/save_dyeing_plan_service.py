"""UC-06: save the monthly targets of Nhuộm HCM."""

from backend.core.base import BaseService
from backend.features.daily_production_report.business.access_business import AccessBusiness
from backend.features.daily_production_report.business.calculation_business import CalculationBusiness
from backend.features.daily_production_report.business.number_text import vn_number
from backend.features.daily_production_report.business.settings_business import SettingsBusiness
from backend.features.daily_production_report.dto.common_dto import ActionResponse
from backend.features.daily_production_report.dto.entry_dto import SaveDyeingPlanRequest
from backend.features.daily_production_report.models.dyeing_monthly_plan import DyeingMonthlyPlan
from backend.features.daily_production_report.models.enums import UnitCode
from backend.features.daily_production_report.repositories.dyeing_plan_repository import DyeingPlanRepository


class SaveDyeingPlanService(BaseService[SaveDyeingPlanRequest, ActionResponse]):
    def __init__(self) -> None:
        self.plans = DyeingPlanRepository()

    def execute(self, request: SaveDyeingPlanRequest) -> ActionResponse:
        access_business = AccessBusiness()
        access = access_business.access_from(self.current_user)
        access_business.ensure_unit(access, UnitCode.DYE_HCM)  # BR-62
        values = request.model_dump(exclude={"month"})
        existing = self.plans.by_month(request.month)
        plan = (
            existing.model_copy(update={**values, "updated_by": access.username})
            if existing
            else DyeingMonthlyPlan(month=request.month, updated_by=access.username, **values)
        )
        SettingsBusiness().ensure_plan(plan)  # BR-22
        self.plans.save(plan)
        daily = CalculationBusiness().dyeing_daily_targets(plan)  # BR-21
        self.logger.info("Saved dyeing plan %s (%s working days)", request.month, request.working_days)
        year, month = request.month.split("-")

        def kg(key: str) -> str:
            value = daily.get(key)
            return vn_number(value) if value is not None else "-"

        return ActionResponse(
            message=f"Đã lưu mục tiêu tháng {month}/{year}: nhuộm {kg('daily_dyeing_kg')} kg/ngày, "
            f"định hình {kg('daily_presetting_kg')}, căng sấy {kg('daily_finishing_kg')}, "
            f"nhập kho {kg('daily_inbound_kg')}."
        )
