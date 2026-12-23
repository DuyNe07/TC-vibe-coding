"""Uploaded Excel files -> models: F-01..F-04 fabric files, F-06 customers, F-10 dyeing process reference (no
business decision here)."""

import re
from datetime import date, datetime
from decimal import Decimal
from typing import Any

from backend.core.base import BaseBuilder, UploadedFileDTO
from backend.core.exceptions import FileProcessingError
from backend.features.woven_costing.constants import (
    COL_AFTER,
    COL_BEFORE,
    COL_CUSTOMER,
    COL_CUSTOMER_CODE,
    COL_FABRIC,
    COL_OC_BUYER,
    COL_OC_COLOR,
    COL_OC_DATE,
    COL_OC_ITEM,
    COL_OC_MATERIAL,
    COL_OC_OC,
    COL_OC_PROCESS,
    COL_PR_ARTICLE,
    COL_PR_BUYER,
    COL_PR_COLOR,
    COL_PR_COLOR_LEVEL,
    COL_PR_DATE,
    COL_PR_JOB,
    COL_PR_OC,
    COL_PR_PROCESS,
    COL_TCFNO,
    COL_TCFNO_INST,
    COL_TEAM,
    COL_TPM,
    COL_VOL_COLOR,
    COL_VOL_COSTS,
    COL_VOL_CUSTOMER,
    COL_VOL_ITEM,
    COL_VOL_JOB_PRICE,
    COL_VOL_KG,
    COL_VOL_KIND,
    COL_VOL_MATERIAL,
    COL_VOL_METERS,
    COL_VOL_OC,
    COL_VOL_PROCESS,
    COL_YNAME,
    MAX_FILE_MB,
    MAX_FILE_ROWS,
    NGC_SE_KIND,
    SPEC_GROUP_FIELDS,
    STD_COLUMNS,
    STD_REQUIRED,
)
from backend.features.woven_costing.exceptions import WovenFileError
from backend.features.woven_costing.models.customer_import import CustomerFileContent, CustomerRecord
from backend.features.woven_costing.models.department_review import OcFileContent, OcUploadRow
from backend.features.woven_costing.models.enums import FabricSource
from backend.features.woven_costing.models.fabric import FabricSpecs
from backend.features.woven_costing.models.fabric_import import FabricFileContent, WeavingRecord, YarnRecord
from backend.features.woven_costing.models.process_reference import ProcessRefFileContent, ProcessRefRecord
from backend.features.woven_costing.models.revenue_report import UnitCosts, VolumeFileContent, VolumeRow
from backend.shared.file_io import ExcelReader
from backend.shared.utils import normalize_key, parse_decimal

HEADER_EXTRA_ROWS = 3
_LETTER = re.compile(r"[A-Za-z]")


def read_raw_rows(file: UploadedFileDTO, sheet: str | int = 0) -> list[list[Any]]:
    """Every non-empty row of a sheet as a list of cells (header included). Too many rows -> BR-70 message."""
    try:
        records = ExcelReader(sheet_name=sheet, header_row=None, max_rows=MAX_FILE_ROWS + HEADER_EXTRA_ROWS).read(file)  # type: ignore[arg-type]
    except FileProcessingError as exc:
        if "more than" in str(exc):
            raise WovenFileError(f"File quá lớn (tối đa {MAX_FILE_MB} MB, 50.000 dòng).") from exc
        raise WovenFileError(
            f"File {file.filename} không đọc được. Hãy kiểm tra đúng file Excel (.xlsx / .xls)."
        ) from exc
    rows = []
    for record in records:
        width = max((int(k) for k in record), default=-1) + 1
        rows.append([record.get(str(i)) for i in range(width)])
    return rows


def text(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value).strip()


def number(value: Any) -> Decimal | None:
    return parse_decimal(value) if not isinstance(value, str) or value.strip() else None


def to_date(value: Any) -> date | None:
    """yyyy/mm/dd (Peace), dd/mm/yyyy (WFX) or an Excel date."""
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    raw = text(value)
    for pattern in ("%Y/%m/%d", "%d/%m/%Y", "%Y-%m-%d", "%d-%m-%Y"):
        try:
            return datetime.strptime(raw[:10], pattern).date()
        except ValueError:
            continue
    return None


def _index(header: list[Any]) -> dict[str, int]:
    index: dict[str, int] = {}
    for i, cell in enumerate(header):
        key = normalize_key(cell)
        if key and key not in index:
            index[key] = i
    return index


class FabricFileReaderBuilder(BaseBuilder[FabricFileContent]):
    """One Peace / WFX file: kind by header (Before -> Weaving control, YNAME -> TCFNO Standard), WFX when the weaving
    file has no TCFNO_INST or the standard file has TPM."""

    def __init__(self, file: UploadedFileDTO) -> None:
        self.file = file

    def build(self) -> FabricFileContent:
        rows = read_raw_rows(self.file)
        header = rows[0] if rows else []
        index = _index(header)
        if normalize_key(COL_BEFORE) in index:
            system = FabricSource.PEACE if normalize_key(COL_TCFNO_INST) in index else FabricSource.WFX
            return self._weaving(rows, index, system)
        if normalize_key(COL_YNAME) in index:
            system = FabricSource.WFX if normalize_key(COL_TPM) in index else FabricSource.PEACE
            return self._standard(rows, header, system)
        missing = [c for c in (COL_TCFNO, COL_FABRIC) if normalize_key(c) not in index] or [COL_BEFORE]
        return FabricFileContent(file_name=self.file.filename, system=FabricSource.PEACE, is_weaving=True,
                                 missing_columns=missing)  # fmt: skip

    def _weaving(self, rows: list[list[Any]], index: dict[str, int], system: FabricSource) -> FabricFileContent:
        missing = [c for c in (COL_TCFNO, COL_FABRIC) if normalize_key(c) not in index]
        content = FabricFileContent(
            file_name=self.file.filename, system=system, is_weaving=True, missing_columns=missing
        )
        if missing:
            return content
        before, after = index[normalize_key(COL_BEFORE)], index.get(normalize_key(COL_AFTER))

        def cell(row: list[Any], name: str) -> Any:
            i = index.get(normalize_key(name))
            return row[i] if i is not None and i < len(row) else None

        records = []
        for row in rows[1:]:
            code = text(cell(row, COL_TCFNO))
            if not code or not _LETTER.search(code):
                continue
            values: dict[str, Decimal | None] = {}
            for prefix, start in (("greige_", before), ("finished_", after)):
                if start is None:
                    continue
                for offset, field in enumerate(SPEC_GROUP_FIELDS):
                    if field and start + offset < len(row):
                        values[prefix + field] = number(row[start + offset])
            records.append(
                WeavingRecord(
                    raw_code=code,
                    fabric_name=text(cell(row, COL_FABRIC)),
                    structure=text(cell(row, "Structure")),
                    fabric_kind=text(cell(row, "Fabric Kind")),
                    tcfno_status=text(cell(row, "TCFNO Status")),
                    created_date=to_date(cell(row, "Date create")),
                    in_charge=text(cell(row, "In-Charge")),
                    remark=text(cell(row, "Remark")),
                    specs=FabricSpecs(**{k: v for k, v in values.items() if v is not None and v >= 0}),
                )
            )
        return content.model_copy(update={"weaving_rows": records})

    def _standard(self, rows: list[list[Any]], header: list[Any], system: FabricSource) -> FabricFileContent:
        missing = [name for name, pos in STD_REQUIRED if pos >= len(header) or not text(header[pos])]
        content = FabricFileContent(file_name=self.file.filename, system=system, is_weaving=False,
                                    missing_columns=missing)  # fmt: skip
        if missing:
            return content

        def cell(row: list[Any], name: str) -> Any:
            pos = STD_COLUMNS[name]
            return row[pos] if pos < len(row) else None

        records = []
        for row in rows[1:]:
            code = text(cell(row, "tcfno"))
            if not code:
                continue
            records.append(
                YarnRecord(
                    raw_code=code,
                    direction=text(cell(row, "direction")),
                    full_yarn_name=text(cell(row, "full_yarn_name")),
                    yarn_code=text(cell(row, "yarn_code")),
                    yarn_name=text(cell(row, "yarn_name")),
                    rate=number(cell(row, "rate")) or Decimal(0),
                    yarn_kind=text(cell(row, "yarn_kind")),
                    raw_yarn_code=text(cell(row, "raw_yarn_code")),
                    raw_yarn_name=text(cell(row, "raw_yarn_name")),
                    raw_rate=number(cell(row, "raw_rate")),
                    tpm=text(cell(row, "tpm")),
                )
            )
        return content.model_copy(update={"yarn_rows": records})


class CustomerFileReaderBuilder(BaseBuilder[CustomerFileContent]):
    """F-06: Team, Customer (required), Mã KH (optional); other columns ignored."""

    def __init__(self, file: UploadedFileDTO) -> None:
        self.file = file

    def build(self) -> CustomerFileContent:
        rows = read_raw_rows(self.file)
        index = _index(rows[0] if rows else [])
        missing = [c for c in (COL_TEAM, COL_CUSTOMER) if normalize_key(c) not in index]
        if missing:
            return CustomerFileContent(file_name=self.file.filename, missing_columns=missing)
        team_i, name_i = index[normalize_key(COL_TEAM)], index[normalize_key(COL_CUSTOMER)]
        code_i = index.get(normalize_key(COL_CUSTOMER_CODE))
        records = []
        for row in rows[1:]:
            records.append(
                CustomerRecord(
                    team=text(row[team_i]) if team_i < len(row) else "",
                    name=text(row[name_i]) if name_i < len(row) else "",
                    customer_code=text(row[code_i]) if code_i is not None and code_i < len(row) else "",
                )
            )
        return CustomerFileContent(file_name=self.file.filename, rows=records)


def _when(value: Any) -> datetime | None:
    """A date cell (datetime / pandas Timestamp); anything else -> None."""
    if isinstance(value, datetime):
        return value
    to_python = getattr(value, "to_pydatetime", None)
    return to_python() if callable(to_python) else None


def _cell_reader(index: dict[str, int]) -> Any:
    def cell(row: list[Any], column: str) -> Any:
        i = index.get(normalize_key(column))
        return row[i] if i is not None and i < len(row) else None

    return cell


class ProcessRefFileReaderBuilder(BaseBuilder[ProcessRefFileContent]):
    """F-10 (2026-11-30): every sheet having ArticleName and Proces / Process; row 1 = header. Rows without an article
    or a process are counted as skipped (BR-106)."""

    def __init__(self, file: UploadedFileDTO) -> None:
        self.file = file

    def build(self) -> ProcessRefFileContent:
        try:
            names = ExcelReader().sheet_names(self.file)  # type: ignore[arg-type]
        except Exception as exc:  # noqa: BLE001 - any unreadable workbook gets the same message
            raise WovenFileError(
                f"File {self.file.filename} không đọc được. Hãy kiểm tra đúng file Excel (.xlsx / .xls)."
            ) from exc
        sheets: list[str] = []
        records: list[ProcessRefRecord] = []
        skipped = 0
        for name in names:
            rows = read_raw_rows(self.file, name)
            index = _index(rows[0] if rows else [])
            article_i = index.get(normalize_key(COL_PR_ARTICLE))
            process_i = next((index[normalize_key(c)] for c in COL_PR_PROCESS if normalize_key(c) in index), None)
            if article_i is None or process_i is None:
                continue
            sheets.append(name)

            cell = _cell_reader(index)

            for row in rows[1:]:
                article = text(row[article_i]) if article_i < len(row) else ""
                process = " ".join(text(row[process_i]).split()) if process_i < len(row) else ""
                if not article or not process:
                    skipped += 1
                    continue
                records.append(
                    ProcessRefRecord(
                        sheet=name,
                        process_date=_when(cell(row, COL_PR_DATE)),
                        buyer=text(cell(row, COL_PR_BUYER)),
                        oc_no=text(cell(row, COL_PR_OC)),
                        job_order_no=text(cell(row, COL_PR_JOB)),
                        article=article,
                        color=text(cell(row, COL_PR_COLOR)),
                        color_level=text(cell(row, COL_PR_COLOR_LEVEL)),
                        process=process,
                    )
                )
        return ProcessRefFileContent(file_name=self.file.filename, sheets=sheets, rows=records, skipped=skipped)


def is_ngc_se(kind: str) -> bool:
    """BR-213: column "Loại hàng" = "NGC se" (case and spaces ignored)."""
    return "".join((kind or "").upper().split()) == "".join(NGC_SE_KIND.upper().split())


class VolumeFileReaderBuilder(BaseBuilder[VolumeFileContent]):
    """F-13 (2026-12-02): first sheet, row 1 = header; OC and Sản lượng required (BR-120). An OC written twice is summed;
    the 8 đ/m columns are read only when at least one of them has a number. 2026-12-22 (d) BR-213: a row whose
    "Loại hàng" is "NGC se" needs no OC; its quantity is kg, prices đ/kg, "Giá nhận GC" read; each row kept apart."""

    def __init__(self, file: UploadedFileDTO) -> None:
        self.file = file
        self.has_columns = False

    def build(self) -> VolumeFileContent:
        rows = read_raw_rows(self.file)
        index = _index(rows[0] if rows else [])

        def column(names: tuple[str, ...]) -> int | None:
            return next((index[normalize_key(n)] for n in names if normalize_key(n) in index), None)

        def cell(row: list[Any], i: int | None) -> Any:
            return row[i] if i is not None and i < len(row) else None

        oc_i, meters_i = column(COL_VOL_OC), column(COL_VOL_METERS)
        self.has_columns = oc_i is not None and meters_i is not None
        texts = {"item_code": column(COL_VOL_ITEM), "kind": column(COL_VOL_KIND),
                 "customer": column(COL_VOL_CUSTOMER), "process": column(COL_VOL_PROCESS),
                 "material": column(COL_VOL_MATERIAL), "color_level": column(COL_VOL_COLOR)}  # fmt: skip
        kg_i, job_i = column(COL_VOL_KG), column(COL_VOL_JOB_PRICE)
        kind_i = texts["kind"]
        cost_i = {field: column(names) for field, names in COL_VOL_COSTS.items()}
        found: dict[str, VolumeRow] = {}
        errors: list[str] = []
        for number, row in enumerate(rows[1:] if self.has_columns else [], start=2):
            oc = " ".join(text(cell(row, oc_i)).split()).rstrip(",")
            se = is_ngc_se(text(cell(row, kind_i)))
            if not oc and not se:
                continue
            meters = parse_decimal(cell(row, meters_i))
            if meters is None or meters <= 0:
                errors.append(f"Dòng {number}: sản lượng phải là số lớn hơn 0.")
                continue
            if se and not text(cell(row, texts["item_code"])).strip():
                errors.append(f"Dòng {number}: hàng NGC se cần ghi tên sợi ở cột Mặt hàng.")
                continue
            costs = {f: parse_decimal(cell(row, i)) for f, i in cost_i.items()}
            unit = UnitCosts(**{f: v or Decimal(0) for f, v in costs.items()}) if any(costs.values()) else None
            kg = parse_decimal(cell(row, kg_i))
            key = "".join(oc.upper().split())
            values = {f: " ".join(text(cell(row, i)).split()) for f, i in texts.items()}
            if se:  # BR-213: kg, đ/kg, price received; never summed with another row
                values["kind"] = NGC_SE_KIND
                found[f"#NGCSE{number}"] = VolumeRow(oc_no=oc, meters=meters, kg=kg, unit_costs=unit, unit_name="kg",
                                                     job_price=parse_decimal(cell(row, job_i)), **values)  # fmt: skip
            elif key in found:  # same OC twice: quantities summed, first texts / prices kept
                old = found[key]
                found[key] = old.model_copy(update={"meters": old.meters + meters,
                                                    "kg": (old.kg or 0) + kg if kg is not None else old.kg})  # fmt: skip
            else:
                found[key] = VolumeRow(oc_no=oc, meters=meters, kg=kg, unit_costs=unit, **values)
        return VolumeFileContent(file_name=self.file.filename, rows=list(found.values()), errors=errors)


class OcFileReaderBuilder(BaseBuilder[OcFileContent]):
    """F-11 (2026-12-02): first sheet, row 1 = header; OC required, the other columns optional (BR-116). Rows without OC
    are skipped; an OC written twice keeps its last row. ``has_oc_column`` tells the service to refuse the file."""

    def __init__(self, file: UploadedFileDTO) -> None:
        self.file = file
        self.has_oc_column = False

    def build(self) -> OcFileContent:
        rows = read_raw_rows(self.file)
        index = _index(rows[0] if rows else [])

        def column(names: tuple[str, ...]) -> int | None:
            return next((index[normalize_key(n)] for n in names if normalize_key(n) in index), None)

        positions = {
            "oc_no": column(COL_OC_OC), "item_code": column(COL_OC_ITEM), "dye_material": column(COL_OC_MATERIAL),
            "color_level": column(COL_OC_COLOR), "process": column(COL_OC_PROCESS), "buyer": column(COL_OC_BUYER),
        }  # fmt: skip
        date_i = column(COL_OC_DATE)
        self.has_oc_column = positions["oc_no"] is not None
        found: dict[str, OcUploadRow] = {}
        skipped = 0
        for row in rows[1:] if self.has_oc_column else []:
            values = {
                field: (" ".join(text(row[i]).split()) if i is not None and i < len(row) else "")
                for field, i in positions.items()
            }
            if not values["oc_no"]:
                skipped += 1
                continue
            when = _when(row[date_i]) if date_i is not None and date_i < len(row) else None
            key = "".join(values["oc_no"].upper().split())
            found.pop(key, None)  # an OC written twice keeps its last row, in file order
            found[key] = OcUploadRow(process_date=when, **values)
        return OcFileContent(file_name=self.file.filename, rows=list(found.values()), skipped=skipped)
