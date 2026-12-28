"""BR-165..BR-168 (extension 2026-12-08): a dyeing job order from the sales NGC Excel file F-20.

The app reads only what sales typed in sheet ``Input`` (BR-166) and calculates every line like a job order made by
hand (BR-92..BR-95); sheet ``Output`` is read only to compare (BR-168). The customer follows BR-161."""

from datetime import date
from decimal import Decimal
from typing import Any

from openpyxl.utils import column_index_from_string, get_column_letter

from backend.core.base import BaseBusiness
from backend.core.exceptions import AppError
from backend.features.woven_costing.business.costsheet_business import CostsheetBusiness
from backend.features.woven_costing.business.costsheet_import_business import (
    CUSTOMER_NOT_FOUND,
    G_CUSTOMER,
    G_RATE,
    HUNDRED,
    ITEMS,
    RATE_GAP,
    CostsheetImportBusiness,
    decimal,
    fmt,
    key,
    text,
)
from backend.features.woven_costing.business.dyeing_job_business import ITEM_CODE_MAX, MAX_REPEAT, DyeingJobBusiness
from backend.features.woven_costing.business.norm_lookup_business import NormLookupBusiness
from backend.features.woven_costing.constants import (
    BLENDED,
    LIST_SPECIAL_DYES,
    LIST_WR,
    TCDN_COLOR_ALL,
    TCDN_COLORS,
    TCDN_MATERIALS,
    TCDN_PRICED_STAGES,
    TCDN_STANDARD_PREFIX,
)
from backend.features.woven_costing.exceptions import WovenFileError
from backend.features.woven_costing.models.cost_items import CostItems
from backend.features.woven_costing.models.costing_data import CostingData
from backend.features.woven_costing.models.costsheet_import import Anomaly
from backend.features.woven_costing.models.costsheet_input import NamedCost, TcdnDyeingInput, TcdnStageInput
from backend.features.woven_costing.models.dyeing_job import DyeingJob, DyeingJobLine
from backend.features.woven_costing.models.dyeing_job_import import (
    JobCompareRow,
    JobExcelGrid,
    JobFileHeader,
    JobFileLine,
    JobImportOutcome,
)
from backend.features.woven_costing.models.enums import DyePlant
from backend.features.woven_costing.models.norm_set import NormTables
from backend.shared.utils import strip_accents

ZERO = Decimal(0)
ONE = Decimal(1)
FLAG_PCT = Decimal(1)  # BR-168: total norm more than 1 % apart
TITLE_KEY = "GIACONGNHUOM"
NOT_TEMPLATE = ('File không đúng mẫu phiếu gia công nhuộm (không có sheet Input với tiêu đề "BẢNG NHẬP THÔNG TIN ĐƠN '
                'HÀNG GIA CÔNG NHUỘM").')  # fmt: skip
HCM_FILE = "File là phiếu gia công đơn vị HCM, app chưa nhận mẫu này: hãy nhập tay ở trang Gia công nhuộm."
NO_LINES = "File chưa có dòng mã hàng nào (dòng 11–25, cột Mã vải)."
DRAFT_NUMBER = "(chưa lưu)"
ROWS = range(11, 26)
HEADER_ROW = 10
STAGE_COLUMNS = range(column_index_from_string("R"), column_index_from_string("AR") + 1)
REPEAT_COLUMNS = range(column_index_from_string("AS"), column_index_from_string("BS") + 1)
FEATURE_COLUMNS = (("BT", "BU"), ("BV", "BW"))
QUOTE_COLUMNS = dict(zip(ITEMS, ("CA", "CB", "CC", "CD", "CE", "CF", "CG"), strict=True))
REPEAT_SUFFIX = "_2"
YES_TEXTS = ("true", "x", "có", "co")
REQUIRED = (("G", "g/m", "g_per_m"), ("H", "g/m2", "g_per_m2"), ("P", "số lượng", "quantity_m"),
            ("Q", "đơn giá nhận GC", "job_price_vnd"))  # fmt: skip


def _letter(index: int) -> str:
    return get_column_letter(index)


class DyeingJobImportBusiness(BaseBusiness[DyeingJob]):
    def __init__(self) -> None:
        self.errors: list[str] = []
        self.cells: dict[str, Any] = {}
        self.customer_problem = ""
        self.customer_missing = False

    # ---- BR-165 ------------------------------------------------------------------------------------------------------
    def template(self, grid: JobExcelGrid) -> None:
        """Sheet Input with the title of the NGC template, plant TCDN, at least one item row."""
        title = strip_accents(text(grid.input.get("B1"))).upper().replace(" ", "")
        if not grid.has_input or TITLE_KEY not in title:
            raise WovenFileError(NOT_TEMPLATE)
        if "HCM" in strip_accents(text(grid.input.get("C5"))).upper():
            raise WovenFileError(HCM_FILE)
        if not any(text(grid.input.get(f"C{r}")) for r in ROWS):
            raise WovenFileError(NO_LINES)

    # ---- BR-166 cells ------------------------------------------------------------------------------------------------
    def _num(self, address: str) -> Decimal | None:
        value = self.cells.get(address)
        try:
            return decimal(value)
        except ValueError:
            self.errors.append(f'Ô {address}: "{text(value)}" không phải số.')
            return None

    def _rate(self, address: str, label: str) -> Decimal:
        value = self._num(address) or ZERO
        if not ZERO <= value < ONE:
            self.errors.append(f"Ô {address}: {label} phải từ 0 đến dưới 100%.")
            return ZERO
        return value

    def _tick(self, address: str) -> tuple[bool, Decimal | None]:
        """A stage column: TRUE or a number > 0 = the stage is done; the number is kept (chemical price)."""
        value = self.cells.get(address)
        if isinstance(value, bool):
            return value, None
        if isinstance(value, str) and key(value) in YES_TEXTS:
            return True, None
        if isinstance(value, str) and key(value) == "false":
            return False, None
        amount = self._num(address)
        return amount is not None and amount > 0, amount

    def _repeat(self, address: str) -> int:
        value = self._num(address)
        if value is None:
            return 0
        if value != value.to_integral() or not 0 <= value <= MAX_REPEAT:
            self.errors.append(f"Ô {address}: số lần xử lý thêm phải từ 0 đến {MAX_REPEAT}.")
            return 0
        return int(value)

    def header(self) -> JobFileHeader:
        return JobFileHeader(
            contract_no=text(self.cells.get("C3"))[:60], customer_name=text(self.cells.get("C4")),
            dye_plant=text(self.cells.get("C5")), exchange_rate=self._num("C6"), job_form=text(self.cells.get("C7")),
        )  # fmt: skip

    def stages(self, row: int) -> list[TcdnStageInput]:
        """R..AR ticks (stage names of row 10) + AS..BS repeat counts of the stage with the same name. Fix 2026-12-25:
        like the file, 0 in Santa / Bonding / Coating / Soaping = the stage is done with chemicals at 0; only an empty
        cell leaves it out."""
        found: dict[str, TcdnStageInput] = {}
        for column in STAGE_COLUMNS:
            name = text(self.cells.get(f"{_letter(column)}{HEADER_ROW}"))
            done, amount = self._tick(f"{_letter(column)}{row}")
            priced = any(key(name) == key(p) for p in TCDN_PRICED_STAGES)
            if name and (done or (priced and amount == ZERO)):
                found[key(name)] = TcdnStageInput(name=name, chemical_price=amount if priced else None)
        for column in REPEAT_COLUMNS:
            name = text(self.cells.get(f"{_letter(column)}{HEADER_ROW}")).removesuffix(REPEAT_SUFFIX).strip()
            count = self._repeat(f"{_letter(column)}{row}")
            if name and count:
                stage = found.get(key(name), TcdnStageInput(name=name))
                found[key(name)] = stage.model_copy(update={"repeat_count": count})
        return list(found.values())

    def line(self, row: int) -> DyeingJobLine:
        quoted = {item: self._num(f"{column}{row}") or ZERO for item, column in QUOTE_COLUMNS.items()}
        features = [
            NamedCost(name=text(self.cells.get(f"{n}{row}")), amount=self._num(f"{a}{row}"))
            for n, a in FEATURE_COLUMNS
            if text(self.cells.get(f"{n}{row}"))
        ]  # fmt: skip
        return DyeingJobLine(
            finished_bc_rate=self._rate(f"B{row}", "% TP B/C"),
            item_code=text(self.cells.get(f"C{row}")),
            style=text(self.cells.get(f"D{row}")),
            oc_no=text(self.cells.get(f"E{row}")),
            odno=text(self.cells.get(f"F{row}")),
            g_per_m=self._num(f"G{row}"),
            g_per_m2=self._num(f"H{row}"),
            shrinkage=self._rate(f"I{row}", "độ co"),
            quantity_m=self._num(f"P{row}"),
            job_price_vnd=self._num(f"Q{row}"),
            tcdn_dyeing=TcdnDyeingInput(
                dye_material=text(self.cells.get(f"J{row}")),
                color_level=text(self.cells.get(f"K{row}")),
                special_dye=text(self.cells.get(f"L{row}")),
                special_dye_chemical_price=self._num(f"M{row}"),
                wr_chemical=text(self.cells.get(f"O{row}")),
                extra_stages=self.stages(row),
                special_features=features,
            ),
            quoted_items=CostItems(**quoted),
        )

    def _output(self, grid: JobExcelGrid, address: str) -> Decimal | None:
        try:
            return decimal(grid.output.get(address))
        except ValueError:
            return None  # 4.39a: an Excel number that is no number is left empty

    def read(self, grid: JobExcelGrid) -> tuple[JobFileHeader, list[JobFileLine]]:
        self.errors, self.cells = [], grid.input
        header = self.header()
        lines = []
        for row in ROWS:
            if not text(self.cells.get(f"C{row}")):
                continue
            out = row - 1  # BR-168: row of sheet Output = row of sheet Input - 1
            lines.append(JobFileLine(row=row, line=self.line(row), excel_total=self._output(grid, f"K{out}"),
                                     excel_finished=self._output(grid, f"L{out}"),
                                     excel_gp_pct=self._output(grid, f"Q{out}")))  # fmt: skip
        return header, lines

    # ---- BR-167 ------------------------------------------------------------------------------------------------------
    def _pick(self, value: str, options: list[str] | tuple[str, ...], address: str, list_name: str) -> str:
        if not value:
            return ""
        found = next((o for o in options if key(o) == key(value)), None)
        if found is None:
            self.errors.append(f'Ô {address}: "{value}" không có trong danh sách {list_name}.')
            return value
        return found

    def _stage_address(self, name: str, row: int) -> str:
        for column in [*STAGE_COLUMNS, *REPEAT_COLUMNS]:
            header = text(self.cells.get(f"{_letter(column)}{HEADER_ROW}")).removesuffix(REPEAT_SUFFIX).strip()
            if key(header) == key(name):
                return f"{_letter(column)}{HEADER_ROW}"
        return f"R{row}"

    def check(self, lines: list[JobFileLine], tables: NormTables) -> list[JobFileLine]:
        """Values of the lists of the app, written like the lists; the data BR-97 needs."""
        lookup = NormLookupBusiness(tables)
        stages = [p.code for p in tables.tcdn_processes if not p.code.startswith(TCDN_STANDARD_PREFIX)]
        checked = []
        for number, file_line in enumerate(lines, start=1):
            row, line = file_line.row, file_line.line
            d = line.tcdn_dyeing
            dyeing = d.model_copy(update={
                "dye_material": self._pick(d.dye_material, TCDN_MATERIALS, f"J{row}", "nguyên liệu nhuộm"),
                "color_level": self._pick(d.color_level, [*TCDN_COLORS, TCDN_COLOR_ALL, BLENDED], f"K{row}", "cấp màu"),
                "special_dye": self._pick(d.special_dye, lookup.list_values(LIST_SPECIAL_DYES), f"L{row}",
                                          "phẩm nhuộm đặc biệt"),
                "wr_chemical": self._pick(d.wr_chemical, lookup.list_values(LIST_WR), f"O{row}", "hóa chất WR"),
                "extra_stages": [s.model_copy(update={"name": self._pick(s.name, stages, self._stage_address(s.name, row),
                                                                        "công đoạn TCDN")}) for s in d.extra_stages],
            })  # fmt: skip
            for column, label, field in REQUIRED:
                value = getattr(line, field)
                if value is None or value <= 0:
                    self.errors.append(f"Ô {column}{row} (dòng {number}): vui lòng nhập {label}.")
            if len(line.item_code) > ITEM_CODE_MAX:  # BR-97
                self.errors.append(f"Ô C{row} (dòng {number}): mã hàng tối đa {ITEM_CODE_MAX} ký tự.")
            checked.append(file_line.model_copy(update={"line": line.model_copy(update={"tcdn_dyeing": dyeing})}))
        return checked

    def customer(self, name: str, customers: list[str], chosen: str) -> tuple[str, list[Anomaly]]:
        """BR-161: a usable file customer is taken; otherwise the customer sales chose (an anomaly when the file had
        a name)."""
        matcher = CostsheetImportBusiness()
        found = matcher.customer(name, customers) if name else ""
        picked = chosen if chosen in customers else ""
        self.customer_missing = not found
        notes = list(matcher.notes)  # "Shikibo" -> "SHIKIBO GROUP" (BR-129) is noted by the matcher
        if not found and picked and name:
            notes.append(Anomaly(group=G_CUSTOMER, content=matcher.customer_problem or CUSTOMER_NOT_FOUND,
                                 in_file=name, app_value=picked))  # fmt: skip
        return picked or found, notes

    # ---- BR-168 ------------------------------------------------------------------------------------------------------
    def compare(self, lines: list[JobFileLine], job: DyeingJob) -> list[JobCompareRow]:
        rows = []
        for number, (file_line, result) in enumerate(zip(lines, job.result.lines, strict=False), start=1):
            excel, app = file_line.excel_total, result.cost_per_m
            difference = app - excel if excel is not None else None
            pct = difference / abs(excel) * HUNDRED if difference is not None and excel else None
            rows.append(JobCompareRow(
                line_no=number, item_code=file_line.line.item_code, total_excel=excel, total_app=app,
                finished_excel=file_line.excel_finished, finished_app=result.cost_per_m_finished,
                gp_pct_excel=file_line.excel_gp_pct, gp_pct_app=result.gp_pct, difference=difference,
                difference_pct=pct, flagged=pct is not None and abs(pct) > FLAG_PCT,
            ))  # fmt: skip
        return rows

    # ---- UC-97 / UC-98: the whole check + calculation ----------------------------------------------------------------
    def prepare(
        self,
        grid: JobExcelGrid,
        customers: list[str],
        data: CostingData,
        maker: tuple[str, str, str],
        today: date,
        chosen: str = "",
    ) -> JobImportOutcome:
        self.template(grid)
        header, lines = self.read(grid)
        customer, notes = self.customer(header.customer_name, customers, chosen)
        missing = self.customer_missing
        try:
            tables = CostsheetBusiness().norm_set_on(data, today).tables
        except AppError as exc:
            self.errors.append(exc.message)
            tables = None
        if tables is not None:
            lines = self.check(lines, tables)
        if self.errors:
            return JobImportOutcome(header=header, lines=lines, errors=list(dict.fromkeys(self.errors)),
                                    customer_missing=missing)  # fmt: skip
        username, name, team = maker
        job = DyeingJob(
            job_no=DRAFT_NUMBER, contract_no=header.contract_no, customer_name=customer, dye_plant=DyePlant.TCDN,
            costing_date=today, sales_username=username, sales_name=name, team=team, created_by=username,
            lines=[f.line for f in lines],
        )  # fmt: skip
        try:
            job = DyeingJobBusiness().recalculate(job, data)
        except AppError as exc:
            return JobImportOutcome(header=header, lines=lines, errors=[exc.message], customer_missing=missing)
        rate = header.exchange_rate
        if rate is not None and abs(rate - job.exchange_rate) > RATE_GAP:
            notes.append(Anomaly(group=G_RATE, content=f"Tỷ giá tháng {today:%m/%Y}", in_file=fmt(rate),
                                 app_value=fmt(job.exchange_rate)))  # fmt: skip
        return JobImportOutcome(header=header, lines=lines, job=job, compare=self.compare(lines, job),
                                anomalies=notes, customer_missing=missing)  # fmt: skip
