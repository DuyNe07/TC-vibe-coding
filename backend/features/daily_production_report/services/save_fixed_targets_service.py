"""UC-15: save the fixed targets table of Screen 5 (a changed row adds / overwrites a dated value, BR-61)."""

from backend.core.base import BaseService
from backend.core.exceptions import BusinessRuleViolation
from backend.features.daily_production_report.business.access_business import AccessBusiness
from backend.features.daily_production_report.business.number_text import vn_plain
from backend.features.daily_production_report.business.settings_business import SettingsBusiness
from backend.features.daily_production_report.constants import FIRST_DAY, TARGET_ITEMS
from backend.features.daily_production_report.dto.common_dto import ActionResponse
from backend.features.daily_production_report.dto.settings_dto import SaveFixedTargetsRequest
from backend.features.daily_production_report.models.fixed_target import FixedTarget
from backend.features.daily_production_report.repositories.fixed_target_repository import FixedTargetRepository

NO_CHANGE = "Không có thay đổi nào."


class SaveFixedTargetsService(BaseService[SaveFixedTargetsRequest, ActionResponse]):
    def __init__(self) -> None:
        self.targets = FixedTargetRepository()

    def execute(self, request: SaveFixedTargetsRequest) -> ActionResponse:
        access_business, settings = AccessBusiness(), SettingsBusiness()
        access = access_business.access_from(self.current_user)
        access_business.ensure_approver(access)
        items = {(item.unit_code, item.item_code): item for item in TARGET_ITEMS}
        to_save: list[FixedTarget] = []
        messages: list[str] = []
        for row in request.rows:
            unit = access_business.unit_of(row.unit_code)
            item = items.get((unit, row.item_code))
            if item is None:
                raise BusinessRuleViolation(message=f"Không có chỉ tiêu {row.item_code} của đơn vị này.")
            settings.ensure_target(row.value, row.effective_from, item.label)  # BR-13, BR-61
            stored = self.targets.find_row(unit, row.item_code, row.effective_from)  # type: ignore[arg-type]
            current = stored.value if stored else (item.default if row.effective_from == FIRST_DAY else None)
            if current is not None and current == row.value:
                continue  # unchanged row
            values = {"value": row.value, "updated_by": access.username}
            to_save.append(
                stored.model_copy(update=values)
                if stored
                else FixedTarget(unit_code=unit, item_code=row.item_code, effective_from=row.effective_from, **values)  # type: ignore[arg-type]
            )
            messages.append(f"Đã lưu: {item.label} = {vn_plain(row.value)} áp dụng từ {row.effective_from:%d/%m/%Y}.")  # type: ignore[arg-type]
        if to_save:
            self.targets.save_many(to_save)
        self.logger.info("Fixed targets saved: %s changed rows", len(to_save))
        return ActionResponse(message=" ".join(messages) or NO_CHANGE)
