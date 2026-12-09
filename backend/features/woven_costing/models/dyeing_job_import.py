"""4.39 (extension 2026-12-08, F-20, UC-97..UC-99): a dyeing job order created from the sales NGC Excel file.

One new table (``DyeingJobImport``); the job order itself is an ordinary job order (4.21, 4.22). The other classes are
what the app reads from the file before it decides anything (not stored)."""

from decimal import Decimal
from typing import Any

from pydantic import Field

from backend.core.base import BaseEntity, BaseValueObject
from backend.features.woven_costing.models.costsheet_import import Anomaly
from backend.features.woven_costing.models.dyeing_job import DyeingJob, DyeingJobLine


class JobExcelGrid(BaseValueObject):
    """The cells of sheets ``Input`` and ``Output``: address ("C11") -> value (formula cells give their last value)."""

    file_name: str = ""
    has_input: bool = True
    input: dict[str, Any] = Field(default_factory=dict)
    output: dict[str, Any] = Field(default_factory=dict)


class JobFileHeader(BaseValueObject):
    """BR-166 header cells C3..C7."""

    contract_no: str = ""
    customer_name: str = ""
    dye_plant: str = ""
    exchange_rate: Decimal | None = None
    job_form: str = ""


class JobFileLine(BaseValueObject):
    """One item row (11-25) of sheet Input + the numbers of its row of sheet Output (BR-168)."""

    row: int
    line: DyeingJobLine
    excel_total: Decimal | None = None
    excel_finished: Decimal | None = None
    excel_gp_pct: Decimal | None = None


class JobCompareRow(BaseValueObject):
    """4.39a."""

    line_no: int
    item_code: str = ""
    total_excel: Decimal | None = None
    total_app: Decimal | None = None
    finished_excel: Decimal | None = None
    finished_app: Decimal | None = None
    gp_pct_excel: Decimal | None = None
    gp_pct_app: Decimal | None = None
    difference: Decimal | None = None
    difference_pct: Decimal | None = None
    flagged: bool = False


class JobImportOutcome(BaseValueObject):
    """UC-97 / UC-98: the file checked (``errors`` -> no job order) or the draft job order calculated."""

    header: JobFileHeader = Field(default_factory=JobFileHeader)
    lines: list[JobFileLine] = Field(default_factory=list)
    errors: list[str] = Field(default_factory=list)
    job: DyeingJob | None = None
    compare: list[JobCompareRow] = Field(default_factory=list)
    anomalies: list[Anomaly] = Field(default_factory=list)
    customer_missing: bool = False  # BR-161: the file customer cannot be used -> sales choose one


class DyeingJobImport(BaseEntity):
    """4.39 one dyeing job order created from a file."""

    job_id: str
    job_no: str
    file_name: str = ""
    uploaded_by: str = ""
    uploaded_by_name: str = ""
    job_form: str = ""
    excel_exchange_rate: Decimal | None = None
    compare_rows: list[JobCompareRow] = Field(default_factory=list)
    anomalies: list[Anomaly] = Field(default_factory=list)
