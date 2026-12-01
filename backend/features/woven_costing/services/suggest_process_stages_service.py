"""UC-55 Lấy công đoạn từ Process reference (extension 2026-11-30, BR-109): fills the tables, saves nothing."""

from datetime import date

from backend.core.base import BaseService
from backend.features.woven_costing.business.access_business import AccessBusiness
from backend.features.woven_costing.business.norm_lookup_business import NormLookupBusiness
from backend.features.woven_costing.business.process_ref_business import NO_REFERENCE, ProcessRefBusiness
from backend.features.woven_costing.constants import TCDN_STANDARD_PREFIX
from backend.features.woven_costing.dto.costsheet_dto import NamedCostDTO, TcdnOutsourcingDTO, TcdnStageInputDTO
from backend.features.woven_costing.dto.process_ref_dto import SuggestStagesRequest, SuggestStagesResponse
from backend.features.woven_costing.models.costsheet_input import NamedCost, TcdnOutsourcing, TcdnStageInput
from backend.features.woven_costing.repositories.norm_repository import NormSetRepository
from backend.features.woven_costing.repositories.process_ref_repository import (
    ProcessRefRowRepository,
    ProcessRefUploadRepository,
)


class SuggestProcessStagesService(BaseService[SuggestStagesRequest, SuggestStagesResponse]):
    def __init__(self, norms: NormSetRepository | None = None, today: date | None = None) -> None:
        self.norms = norms or NormSetRepository()
        self.today = today or date.today()

    def execute(self, request: SuggestStagesRequest) -> SuggestStagesResponse:
        AccessBusiness().ensure_use_case(self.current_user, "UC-55")
        current = ProcessRefUploadRepository().current()  # BR-107: the latest upload is the one in use
        rows = ProcessRefRowRepository().of_upload(current.id) if current is not None else []
        found = ProcessRefBusiness().find(rows, request.code, request.oc_no, request.by_prefix)
        if not found:
            return SuggestStagesResponse(
                extra_stages=request.extra_stages,
                special_features=request.special_features,
                outsourcing_lines=request.outsourcing_lines,
                message=NO_REFERENCE,
            )
        chosen = self.norms.by_code(request.norm_set_code) if request.norm_set_code else None
        norm_set = chosen or self.norms.effective_on(self.today)
        standard, options = "", []
        if norm_set is not None:
            standard = NormLookupBusiness(norm_set.tables).tcdn_standard_processes().get(request.dye_material, "")
            options = [p.code for p in norm_set.tables.tcdn_processes if not p.code.startswith(TCDN_STANDARD_PREFIX)]
        result = ProcessRefBusiness().suggest(
            found[0].process,
            standard,
            options,
            [TcdnStageInput(**s.model_dump()) for s in request.extra_stages],
            [NamedCost(**f.model_dump()) for f in request.special_features],
            [TcdnOutsourcing(**o.model_dump()) for o in request.outsourcing_lines],
            request.job,
        )
        self.logger.info("UC-55 %s: %s added, %s not added", request.code, len(result.added), len(result.not_added))
        return SuggestStagesResponse(
            extra_stages=[TcdnStageInputDTO(**s.model_dump()) for s in result.extra_stages],
            special_features=[NamedCostDTO(**f.model_dump()) for f in result.special_features],
            outsourcing_lines=[TcdnOutsourcingDTO(**o.model_dump()) for o in result.outsourcing_lines],
            added_count=len(result.added),
            message=ProcessRefBusiness.suggestion_message(result),
        )
