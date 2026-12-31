"""BR-241 c, d (2026-12-30): what a costsheet says about the source of its fabric code, and for a code nobody decided
yet the cost with each source (calculated from the saved costsheet, nothing stored)."""

from datetime import date

from backend.core.base import BaseService
from backend.core.exceptions import AppError
from backend.features.woven_costing.business.access_business import AccessBusiness
from backend.features.woven_costing.business.costsheet_business import CostsheetBusiness
from backend.features.woven_costing.business.numbers import vnd_text
from backend.features.woven_costing.dto.standard_dto import SourceCostDTO, SourceStatusRequest, SourceStatusResponse
from backend.features.woven_costing.exceptions import CostsheetNotFoundError
from backend.features.woven_costing.models.costsheet import OPEN_STATUSES
from backend.features.woven_costing.models.enums import FabricSource, StandardStatus
from backend.features.woven_costing.repositories.costing_data import load_costing_data
from backend.features.woven_costing.repositories.costsheet_repository import CostsheetRepository

UNDECIDED = (StandardStatus.OPEN, StandardStatus.NAMES)


class GetSourceStatusService(BaseService[SourceStatusRequest, SourceStatusResponse]):
    def __init__(self, repository: CostsheetRepository | None = None, today: date | None = None) -> None:
        self.repository = repository or CostsheetRepository()
        self.today = today or date.today()

    def execute(self, request: SourceStatusRequest) -> SourceStatusResponse:
        sheet = self.repository.get(request.costsheet_id)
        if sheet is None:
            raise CostsheetNotFoundError("Không tìm thấy costsheet.")
        AccessBusiness().ensure_view(self.current_user, sheet)
        if sheet.status not in OPEN_STATUSES:
            return SourceStatusResponse()
        data = load_costing_data(sheet.tcfno)
        standard = data.standard(sheet.sale_form)
        used = sheet.fabric_source
        if standard is None or data.fabrics is None or not data.fabrics.has_both or used == FabricSource.MANUAL:
            return SourceStatusResponse(used=used)
        costs = []
        if standard.status in UNDECIDED:
            business = CostsheetBusiness()
            for source in data.fabrics.names:
                try:  # the other source on a copy; the source in use keeps its own numbers
                    other = sheet if source == used else business.change_source(sheet, data, source, self.today)
                except AppError as exc:
                    self.logger.info("BR-241 %s with %s not calculated: %s", sheet.label, source, exc.message)
                    continue
                costs.append(SourceCostDTO(source=source, cogs_vnd=other.result.cogs_vnd, gp_pct=other.result.gp_pct,
                                           calculated=other.result.calculated))  # fmt: skip
        note = ""
        if standard.source is None and standard.status in UNDECIDED:
            shown = ", ".join(f"theo {c.source} {vnd_text(c.cogs_vnd) if c.calculated else '(chưa tính được)'}"
                              for c in costs)  # fmt: skip
            note = f"Mã {sheet.tcfno} chưa chốt nguồn chuẩn. Giá vốn {shown} đ/m."
        elif standard.source is not None and standard.source != used:
            note = f"Nguồn chuẩn của mã {sheet.tcfno} là {standard.source}, phiếu đang dùng {used}."
        return SourceStatusResponse(status=standard.status, standard=standard.source, used=used, costs=costs, note=note,
                                    decided_by_name=standard.decided_by_name, decided_at=standard.decided_at)  # fmt: skip
