"""Responses of UC-97..UC-99 (extension 2026-12-08)."""

from backend.core.base import BaseBuilder
from backend.features.woven_costing.builders.costsheet_import_builders import anomaly_rows
from backend.features.woven_costing.dto.dyeing_job_import_dto import (
    DyeingJobImportResponse,
    DyeingJobImportViewResponse,
    JobCompareRowDTO,
    JobImportLineDTO,
)
from backend.features.woven_costing.models.dyeing_job_import import (
    DyeingJobImport,
    JobCompareRow,
    JobFileLine,
    JobImportOutcome,
)


def job_compare_rows(rows: list[JobCompareRow]) -> list[JobCompareRowDTO]:
    return [JobCompareRowDTO(**r.model_dump()) for r in rows]


def _line(number: int, file_line: JobFileLine) -> JobImportLineDTO:
    line = file_line.line
    d = line.tcdn_dyeing
    stages = [f"{s.name} (+{s.repeat_count})" if s.repeat_count else s.name for s in d.extra_stages]
    return JobImportLineDTO(
        line_no=number, item_code=line.item_code, style=line.style, oc_no=line.oc_no, dye_material=d.dye_material,
        color_level=d.color_level, stages=", ".join(stages), features=", ".join(f.name for f in d.special_features),
        quantity_m=line.quantity_m, job_price_vnd=line.job_price_vnd, quoted=line.quoted_items.total > 0,
    )  # fmt: skip


class DyeingJobImportResponseBuilder(BaseBuilder[DyeingJobImportResponse]):
    def __init__(self, file_name: str, outcome: JobImportOutcome, message: str = "", job_id: str = "",
                 job_no: str = "") -> None:  # fmt: skip
        self.file_name = file_name
        self.outcome = outcome
        self.message = message
        self.job_id = job_id
        self.job_no = job_no

    def build(self) -> DyeingJobImportResponse:
        o = self.outcome
        h = o.header
        job = o.job
        return DyeingJobImportResponse(
            file_name=self.file_name, errors=o.errors, contract_no=h.contract_no,
            customer_name=job.customer_name if job is not None else "", customer_missing=o.customer_missing,
            file_customer=h.customer_name, job_form=h.job_form, excel_exchange_rate=h.exchange_rate,
            lines=[_line(n, f) for n, f in enumerate(o.lines, start=1)], compare_rows=job_compare_rows(o.compare),
            anomalies=anomaly_rows(o.anomalies), job_id=self.job_id, job_no=self.job_no, message=self.message,
        )  # fmt: skip


class DyeingJobImportViewBuilder(BaseBuilder[DyeingJobImportViewResponse]):
    def __init__(self, record: DyeingJobImport | None) -> None:
        self.record = record

    def build(self) -> DyeingJobImportViewResponse:
        r = self.record
        if r is None:
            return DyeingJobImportViewResponse()
        return DyeingJobImportViewResponse(
            found=True, file_name=r.file_name, uploaded_by_name=r.uploaded_by_name or r.uploaded_by,
            uploaded_at=r.created_at, job_form=r.job_form, excel_exchange_rate=r.excel_exchange_rate,
            compare_rows=job_compare_rows(r.compare_rows), anomalies=anomaly_rows(r.anomalies),
        )  # fmt: skip
