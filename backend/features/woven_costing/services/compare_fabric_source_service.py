"""UC-114 step 1: cửa sổ so sánh hai nguồn mã vải của phiếu, tính thử với nguồn kia (chưa lưu, BR-232)."""

from datetime import date

from backend.core.base import BaseService, ensure_unchanged
from backend.features.woven_costing.builders.costsheet_input_builder import CostsheetInputBuilder
from backend.features.woven_costing.builders.fabric_compare_builder import FabricCompareBuilder
from backend.features.woven_costing.business.access_business import AccessBusiness
from backend.features.woven_costing.business.costsheet_business import CostsheetBusiness
from backend.features.woven_costing.business.fabric_business import FabricBusiness
from backend.features.woven_costing.business.fabric_source_business import FabricSourceBusiness
from backend.features.woven_costing.dto.costsheet_dto import ChangeFabricSourceRequest, FabricSourceCompareResponse
from backend.features.woven_costing.exceptions import CostsheetNotFoundError
from backend.features.woven_costing.repositories.costing_data import load_costing_data
from backend.features.woven_costing.repositories.costsheet_repository import CostsheetRepository


class CompareFabricSourceService(BaseService[ChangeFabricSourceRequest, FabricSourceCompareResponse]):
    def __init__(self, repository: CostsheetRepository | None = None, today: date | None = None) -> None:
        self.repository = repository or CostsheetRepository()
        self.today = today or date.today()

    def execute(self, request: ChangeFabricSourceRequest) -> FabricSourceCompareResponse:
        access = AccessBusiness()
        user = self.current_user
        access.ensure_use_case(user, "UC-114")
        sheet = self.repository.get(request.costsheet_id)
        if sheet is None:
            raise CostsheetNotFoundError("Không tìm thấy costsheet.")
        ensure_unchanged(request.data_stamp, [sheet])
        access.ensure_owner(user, sheet)
        business, sources = CostsheetBusiness(), FabricSourceBusiness()
        sources.ensure_status(sheet.is_editable_status)
        typed = request.input
        code = FabricBusiness().ensure_code(typed.tcfno if typed and typed.tcfno else sheet.tcfno)
        data = load_costing_data(code)
        wanted = None
        if typed is not None:  # the cells typed and not saved yet count
            if data.fabrics is not None and code != sheet.tcfno:
                sheet = business.use_fabric(sheet, data.fabrics, typed.sale_form, standard=data.standard(typed.sale_form))
                typed = typed.model_copy(update={"yarn_lines": []})
            sheet = CostsheetInputBuilder(sheet, typed, self.today, typed.confirm_yarn_prices).build()
            wanted = {o.code: o.used_value for o in typed.parameter_overrides}
        sources.ensure_can_change(data.fabrics, request.source, code)
        business.check_yarn_tax(sheet)
        before = business.recalculate(sheet, data, self.today, wanted)
        after = business.change_source(before, data, request.source, self.today)
        assert data.fabrics is not None  # guarded by ensure_can_change
        self.logger.info("UC-114 compared %s: %s -> %s", sheet.label, before.fabric_source, request.source)
        unpriced = tuple([y.yarn_name for y in sources.unpriced(s.yarn_lines, s.sale_form)] for s in (before, after))
        return FabricCompareBuilder(data.fabrics, before, after, (unpriced[0], unpriced[1])).build()
