"""UC-54 Xem Process reference của mã hàng (extension 2026-11-30, BR-107; 2026-12-02: + OC files of TCDN)."""

from backend.core.base import BaseService
from backend.features.woven_costing.business.process_ref_business import NO_REFERENCE, ProcessRefBusiness
from backend.features.woven_costing.dto.process_ref_dto import ProcessRefDTO, ProcessRefRequest, ProcessRefResponse
from backend.features.woven_costing.repositories.department_data import reference_rows


class GetProcessRefService(BaseService[ProcessRefRequest, ProcessRefResponse]):
    def execute(self, request: ProcessRefRequest) -> ProcessRefResponse:
        rows = reference_rows()  # BR-107: the latest plant file + the OC files of the TCDN dyeing department
        found = ProcessRefBusiness().find(rows, request.code, request.oc_no, request.by_prefix)
        self.logger.info("UC-54 %s (OC %s): %s processes", request.code, request.oc_no or "-", len(found))
        return ProcessRefResponse(
            references=[ProcessRefDTO(**r.model_dump()) for r in found], message="" if found else NO_REFERENCE
        )
