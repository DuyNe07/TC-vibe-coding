"""DTOs of the dyeing process reference (extension 2026-11-30): UC-52 / UC-53 file, UC-54 lookup, UC-55 stages."""

from datetime import datetime

from pydantic import Field

from backend.core.base import BaseDTO, BaseRequestDTO, BaseResponseDTO, UploadedFileDTO
from backend.features.woven_costing.dto.costsheet_dto import NamedCostDTO, TcdnOutsourcingDTO, TcdnStageInputDTO


class ProcessRefImportRequest(BaseRequestDTO):
    file: UploadedFileDTO


class ProcessRefRowDTO(BaseDTO):
    sheet: str = ""
    process_date: datetime | None = None
    buyer: str = ""
    oc_no: str = ""
    job_order_no: str = ""
    article: str = ""
    color: str = ""
    color_level: str = ""
    process: str = ""


class ProcessRefImportResponse(BaseResponseDTO):
    sheets: list[str] = Field(default_factory=list)
    row_count: int = 0
    skipped_count: int = 0
    article_count: int = 0
    oc_count: int = 0
    unmapped: list[str] = Field(default_factory=list)
    rows: list[ProcessRefRowDTO] = Field(default_factory=list)
    message: str = ""


class ProcessRefUploadDTO(BaseDTO):
    file_name: str = ""
    uploaded_by: str = ""
    uploaded_at: datetime | None = None
    row_count: int = 0
    skipped_count: int = 0
    article_count: int = 0


class ProcessRefUploadsResponse(BaseResponseDTO):
    uploads: list[ProcessRefUploadDTO] = Field(default_factory=list)


class ProcessRefRequest(BaseRequestDTO):
    """``by_prefix``: costsheet (fabric code may be the first 10 characters of the article); False: dyeing job line."""

    code: str = ""
    oc_no: str = ""
    by_prefix: bool = True


class ProcessRefDTO(BaseDTO):
    process: str
    oc_no: str = ""
    process_date: datetime | None = None
    count: int = 1
    matched_oc: bool = False


class ProcessRefResponse(BaseResponseDTO):
    references: list[ProcessRefDTO] = Field(default_factory=list)
    message: str = ""


class SuggestStagesRequest(BaseRequestDTO):
    code: str = ""
    oc_no: str = ""
    by_prefix: bool = True
    job: bool = False
    norm_set_code: str = ""
    dye_material: str = ""
    extra_stages: list[TcdnStageInputDTO] = Field(default_factory=list)
    special_features: list[NamedCostDTO] = Field(default_factory=list)
    outsourcing_lines: list[TcdnOutsourcingDTO] = Field(default_factory=list)


class SuggestStagesResponse(BaseResponseDTO):
    extra_stages: list[TcdnStageInputDTO] = Field(default_factory=list)
    special_features: list[NamedCostDTO] = Field(default_factory=list)
    outsourcing_lines: list[TcdnOutsourcingDTO] = Field(default_factory=list)
    added_count: int = 0
    message: str = ""
