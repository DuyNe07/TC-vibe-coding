"""BR-127..BR-131 (extension 2026-12-02): a costsheet from the sales Excel costing file F-15.

The app reads only what sales typed in the file (BR-128) and decides the rest like a costsheet made by hand (Se / Hồ
ticks, Se lines, cones: BR-06..BR-09, BR-86, BR-100); what the file says differently becomes an anomaly (BR-131)."""

import re
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from typing import Any

from backend.core.base import BaseBusiness
from backend.core.exceptions import AppError
from backend.features.woven_costing.business.costsheet_business import CostsheetBusiness
from backend.features.woven_costing.business.count_business import CountBusiness
from backend.features.woven_costing.business.fabric_business import FabricBusiness
from backend.features.woven_costing.business.fabric_source_business import FabricSourceBusiness
from backend.features.woven_costing.business.hint_business import HintBusiness
from backend.features.woven_costing.business.norm_lookup_business import NormLookupBusiness
from backend.features.woven_costing.business.process_ref_business import WR_STAGE, ProcessRefBusiness, stage_key
from backend.features.woven_costing.constants import (
    BLENDED,
    HCM_COLORS,
    HCM_MATERIALS,
    LIST_HCM_FEATURES,
    LIST_HCM_STAGES,
    LIST_SIZE_MATERIALS,
    LIST_SPECIAL_DYES,
    LIST_WR,
    MAX_COGS_LINES,
    TCDN_COLOR_ALL,
    TCDN_COLORS,
    TCDN_MATERIALS,
    TCDN_STANDARD_PREFIX,
)
from backend.features.woven_costing.exceptions import WovenFileError
from backend.features.woven_costing.models.adjustment import AdjustItem
from backend.features.woven_costing.models.cost_items import CostItems
from backend.features.woven_costing.models.costing_data import CostingData
from backend.features.woven_costing.models.costsheet import Costsheet, FabricSnapshot
from backend.features.woven_costing.models.costsheet_import import (
    Anomaly,
    CompareRow,
    ExcelGrid,
    FileCone,
    FileHeader,
    FileTwist,
    FileYarn,
    HeaderChoice,
    ImportedSheet,
    ImportOutcome,
    NameSuggestion,
)
from backend.features.woven_costing.models.costsheet_input import (
    CogsLine,
    ExtraCost,
    HcmDyeingInput,
    NamedCost,
    PriceInput,
    TcdnDyeingInput,
    TcdnOutsourcing,
    TcdnStageInput,
    WeavingInput,
    YarnLine,
)
from backend.features.woven_costing.models.costsheet_result import AppliedParameter
from backend.features.woven_costing.models.enums import (
    NO_DYEING_FORMS,
    NO_WEAVING_FORMS,
    AdjustKind,
    Currency,
    DyePlant,
    ExtraCostType,
    FabricSource,
    Market,
    OrderType,
    PriceType,
    SaleForm,
    YarnDirection,
)
from backend.features.woven_costing.models.fabric import Fabric, FabricSpecs, FabricYarn
from backend.features.woven_costing.models.norm_set import NormTables
from backend.features.woven_costing.models.parameter_set import APPLIED_FINISHED_BC, APPLIED_GREIGE_BC, ParameterValues
from backend.features.woven_costing.models.process_reference import ProcessRefRow
from backend.features.woven_costing.models.yarn_names import YarnNamePair, YarnNames, yarn_core, yarn_counts
from backend.shared.utils import strip_accents

ZERO = Decimal(0)
HUNDRED = Decimal(100)
FLAG_PCT = Decimal(1)  # BR-130 / BR-131 h: more than 1 %
QTY_PCT = Decimal(1)  # BR-131 b, c: kg more than 1 % apart
RATIO_GAP = Decimal("0.001")  # BR-131 d: 0,1 percentage point
RATE_GAP = Decimal("0.5")
TITLE = "BANG TINH GIA DON HANG VAI DET"
NO_SHEET = "File không đúng mẫu tính giá vải dệt (không có sheet CostSheet)."
NOT_TEMPLATE = 'File không đúng mẫu tính giá vải dệt (thiếu tiêu đề "BẢNG TÍNH GIÁ ĐƠN HÀNG VẢI DỆT").'
UNKNOWN_PLANT = "Không nhận ra file là mẫu HCM hay TCDN."
# fix 2026-12-03 (user choices 4a, 5a)
CHOOSE_SHEET = "File có {count} trang tính giá: {names}. Chọn trang cần tải rồi bấm Kiểm tra file."
JOB_TEMPLATE = ("File là mẫu tính giá gia công nhuộm, chưa nhận ở đây. Chức năng này chỉ nhận mẫu tính giá vải dệt "
                "HCM / TCDN năm 2025–2026; phiếu gia công nhuộm nhập ở trang Gia công nhuộm.")  # fmt: skip
OLD_TEMPLATE = ("File dùng mẫu tính giá cũ (cập nhật {day}), chưa nhận. App chỉ nhận mẫu tính giá năm 2025–2026: "
                "hãy chép số sang mẫu mới rồi tải lại.")  # fmt: skip
JOB_TITLE = "GIA CONG NHUOM"
FIRST_TEMPLATE_YEAR = 2025
_UPDATED = re.compile(r"(\d{1,2})\s*/\s*(\d{1,2})\s*/\s*(\d{4})")
G_CUSTOMER = "Khách hàng"
G_SOURCE = "Nguồn mã vải"
SOURCE_BY_YARN = "Đang dùng Peace vì sợi trong file khớp Peace, không khớp WFX."
SOURCE_CLOSER = "Đang dùng Peace vì sợi trong file gần với Peace hơn WFX."  # BR-241 b (2026-12-30)
G_HEADER = "Thông tin đơn"
WEAVING_JOB_READ = 'File ghi "Mộc" và loại đơn "Gia Công": app hiểu là Gia công dệt'  # BR-245
# BR-242: header cells sales choose on the upload box when the file has nothing the app can use
CHOSEN = {"market": "thị trường", "order_type": "loại đơn hàng", "sale_form": "hình thức bán",
          "order_meters": "số lượng"}  # fmt: skip
COMPARED_ONLY = ("SL Se", "Độ săn", "Cone", "Tỷ giá VNĐ", "Tỷ lệ", "Se", "Hồ")  # cells that only feed BR-131
SPEC_ROWS = ((9, "width_cm"), (10, "weft_density"), (11, "warp_density"), (12, "g_per_m"), (13, "gsm"))
ITEMS = ("chemical", "labor", "depreciation", "power", "fuel", "material", "overhead")
EXTRA_COLUMNS = {
    DyePlant.TCDN: ("U", "V", "W", "X", "Y", "Z", "AA"),
    DyePlant.HCM: ("V", "W", "X", "Y", "Z", "AA", "AB"),
}
WEFT_TWIST, WARP_TWIST = "Ngang", "Dọc"

# ---- BR-128 cells of the two templates (same rows 1-80; dyeing and price parts differ) ------------------------------
HEADER = {
    "customer_name": ("E4", "Khách hàng"), "market": ("H4", "Thị Trường"), "order_type": ("L4", "Loại đơn hàng"),
    "po_no": ("D5", "Số PO#"), "style": ("F5", "Style"), "sale_form": ("H5", "Hình thức bán"),
    "delivery_date": ("L5", "Ngày giao hàng"), "greige_buy_price": ("H6", "Giá vải mộc (đ/M)"),
    "costing_date": ("L6", "Ngày tính giá"), "tcfno": ("D9", "Mặt hàng"), "order_meters": ("D11", "Số Lượng (Mét)"),
    "exchange_rate": ("D13", "Tỷ giá VNĐ"),
}  # fmt: skip
# BR-161 (2026-12-08): the customer is no longer required in the file (sales choose it on the screen)
REQUIRED = ("market", "order_type", "sale_form", "tcfno", "order_meters")
CUSTOMER_NOT_FOUND = "Tên khách hàng trong file chưa có trong danh mục"
CUSTOMER_MANY = "Tên khách hàng trong file khớp nhiều tên trong danh mục"
YARN_ROWS = {YarnDirection.WARP: range(21, 30), YarnDirection.WEFT: range(30, 39)}
TWIST_ROWS = {WARP_TWIST: range(51, 60), WEFT_TWIST: range(60, 69)}
CONE_ROWS = (73, 74)
PRICE_CELLS = {
    DyePlant.TCDN: {"sell": 119, "cogs": 120, "gp": 122, "sa": 123, "commission": 124, "freight": 125,
                    "interest": 128, "vat": 129, "lines": range(119, 130)},
    DyePlant.HCM: {"sell": 117, "cogs": 118, "gp": 120, "sa": 121, "commission": 122, "freight": 123,
                   "interest": 126, "vat": 127, "lines": range(117, 128)},
}  # fmt: skip

# ---- BR-130 parts --------------------------------------------------------------------------------------------------
PART_YARN, PART_TWIST, PART_WEAVING, PART_DYEING = "Sợi + tiêu hao", "Se", "Dệt", "Nhuộm"
PART_COGS, PART_SELL, PART_GP = "Giá vốn", "Giá bán", "GP %"
PARTS = (PART_YARN, PART_TWIST, PART_WEAVING, PART_DYEING, PART_COGS, PART_SELL, PART_GP)

# ---- BR-131 groups --------------------------------------------------------------------------------------------------
G_TWIST_TICK, G_SIZE_TICK, G_TWIST, G_CONE = "Se", "Hồ", "Bảng Se", "Cone"
G_RATIO, G_RATE, G_PARAM, G_STAGE, G_PRICE = "Tỷ lệ sợi", "Tỷ giá", "Tham số", "Công đoạn nhuộm", "Giá"
PARAM_LABELS = {
    "yarn_waste_price": ("Giá thanh lý sợi cặn", False), "bc_fabric_price": ("Giá thanh lý TP B, C", False),
    "sa_rate": ("S&A", True), "vat_rate": ("VAT", True), APPLIED_GREIGE_BC: ("% mộc B, C", True),
    APPLIED_FINISHED_BC: ("% thành phẩm B, C", True),
}  # fmt: skip
_SPACES = re.compile(r"\s+")
DRAFT_NUMBER = "(chưa lưu)"


HEADER_LISTS = ("thị trường", "loại đơn hàng", "hình thức bán")


# ---- cell helpers ---------------------------------------------------------------------------------------------------
def key(value: object) -> str:
    """Lists compared without case, accents kept, extra spaces dropped (Giả định tải từ Excel)."""
    return _SPACES.sub(" ", str(value or "")).strip().casefold()


def name_key(value: object) -> str:
    """Yarn names: without any space, without case (BR-128 b)."""
    return _SPACES.sub("", strip_accents(str(value or ""))).upper()


def is_error(value: Any) -> bool:
    return isinstance(value, str) and value.strip().startswith("#")


def text(value: Any) -> str:
    if value is None or is_error(value):
        return ""
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    if isinstance(value, datetime):
        return value.strftime("%d/%m/%Y")
    return str(value).strip()


def decimal(value: Any) -> Decimal | None:
    """A number of the file; empty / formula error -> None; text that is no number -> ValueError."""
    if value is None or is_error(value) or isinstance(value, bool):
        return None
    if isinstance(value, (int, float, Decimal)):
        return Decimal(str(value))
    raw = str(value).strip().replace(" ", "")
    if not raw:
        return None
    if raw.endswith("%"):
        return decimal(raw[:-1]) / HUNDRED if decimal(raw[:-1]) is not None else None  # type: ignore[operator]
    try:
        return Decimal(raw.replace(",", ""))
    except InvalidOperation as exc:
        raise ValueError(raw) from exc


def to_date(value: Any) -> date | None:
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    raw = text(value)
    for pattern in ("%d/%m/%Y", "%Y-%m-%d", "%d-%m-%Y", "%Y/%m/%d"):
        try:
            return datetime.strptime(raw[:10], pattern).date()
        except ValueError:
            continue
    if raw:
        raise ValueError(raw)
    return None


def fmt(value: Decimal | None, percent: bool = False) -> str:
    if value is None:
        return ""
    if percent:
        return f"{(value * HUNDRED).quantize(Decimal('0.01')):,}%".replace(",", "X").replace(".", ",").replace("X", ".")
    shown = value.quantize(Decimal("0.01")) if value != value.to_integral() else value.quantize(Decimal(1))
    return f"{shown:,}".replace(",", "X").replace(".", ",").replace("X", ".")


def _pct_gap(a: Decimal | None, b: Decimal | None) -> Decimal | None:
    if a is None or b is None or a == 0:
        return None
    return (b - a) / abs(a) * HUNDRED


class CostsheetImportBusiness(BaseBusiness[Costsheet]):
    def __init__(self, draft: bool = False) -> None:
        """``draft`` (BR-242, 2026-12-30): what the app cannot use becomes an item to adjust instead of an error."""
        self.draft = draft
        self.items: list[AdjustItem] = []
        self.header_notes: list[Anomaly] = []
        self.bad_prices: dict[int, str] = {}  # row -> price cell that is no number
        self.names = YarnNames()
        self.unmatched: tuple[list[tuple[YarnDirection, str]], list[tuple[YarnDirection, str]]] = ([], [])
        self.counts = CountBusiness()
        self.errors: list[str] = []
        self.notes: list[Anomaly] = []
        self.cells: dict[str, Any] = {}

    # ---- BR-127 ------------------------------------------------------------------------------------------------
    def template(self, grid: ExcelGrid) -> DyePlant:
        """BR-127: sheet CostSheet with the title; TCDN by "Nguyên liệu Nhuộm:" / "Ngoài QT tiêu chuẩn", HCM by
        "Công đoạn đặc biệt" / "Chọn loại khổ". Fix 2026-12-03 (4a, 5a): several costing sheets -> sales choose one;
        a dyeing-job file and a template updated before 2025 get their own message."""
        choice = self.sheet_choice(grid)
        if choice:
            raise WovenFileError(choice)
        if not grid.has_sheet:
            if any(JOB_TITLE in strip_accents(t).upper() for t in grid.titles.values()):
                raise WovenFileError(JOB_TEMPLATE)
            raise WovenFileError(NO_SHEET)
        if TITLE.replace(" ", "") not in name_key(grid.cells.get("B1")):
            raise WovenFileError(NOT_TEMPLATE)
        updated = _UPDATED.search(text(grid.cells.get("B3")))
        if updated and int(updated.group(3)) < FIRST_TEMPLATE_YEAR:
            raise WovenFileError(OLD_TEMPLATE.format(day=updated.group(0).replace(" ", "")))
        labels = {
            strip_accents(key(v)) for a, v in grid.cells.items() if isinstance(v, str) and _row(a) in range(84, 96)
        }
        tcdn = any("nguyen lieu nhuom:" in x for x in labels) and any("ngoai qt tieu chuan" in x for x in labels)
        hcm = any("cong doan dac biet" in x for x in labels) and any("chon loai kho" in x for x in labels)
        if tcdn == hcm:
            raise WovenFileError(UNKNOWN_PLANT)
        return DyePlant.TCDN if tcdn else DyePlant.HCM

    @staticmethod
    def file_price_type(imported: ImportedSheet) -> PriceType:
        """BR-185 (2026-12-10): the cell "Chi phí vận chuyển và bảo hiểm" empty or 0 -> FOB, more than 0 -> CIF."""
        return PriceType.CIF if imported.price.freight_insurance > 0 else PriceType.FOB

    def sheet_choice(self, grid: ExcelGrid) -> str:
        """BR-127 (fix 2026-12-03, 4a): the message asking sales to choose the costing sheet ("" = nothing to choose)."""
        if grid.sheet_name or len(grid.sheet_options) < 2:
            return ""
        return CHOOSE_SHEET.format(count=len(grid.sheet_options), names=", ".join(grid.sheet_options))

    # ---- BR-128: read ------------------------------------------------------------------------------------------
    def _num(self, address: str, label: str) -> Decimal | None:
        try:
            return decimal(self.cells.get(address))
        except ValueError:
            self._bad_cell(address, label, f'Ô {address}: "{text(self.cells.get(address))}" không phải số. ({label})')
            return None

    def _item(self, kind: AdjustKind, **values: Any) -> None:
        item = AdjustItem(kind=kind, **values)
        same = [(i.kind, i.cell, i.direction, i.yarn_name) for i in self.items if i.cell or i.yarn_name]
        if (item.kind, item.cell, item.direction, item.yarn_name) not in same:
            self.items.append(item)

    def _bad_cell(self, address: str, label: str, message: str) -> None:
        """BR-129 error, or in a draft (BR-242) an item, a price to type or only an anomaly."""
        if not self.draft:
            self.errors.append(message)
            return
        found = text(self.cells.get(address))
        if label == "Giá sợi":
            self.bad_prices[_row(address)] = found
        elif label in COMPARED_ONLY:
            note = Anomaly(group=G_HEADER, content=f"Ô {address} ({label}) không phải số, app bỏ qua", in_file=found)
            if note not in self.header_notes:
                self.header_notes.append(note)
        elif address != HEADER["order_meters"][0]:  # the meters are chosen on the upload box
            self._item(AdjustKind.BAD_CELL, cell=address, label=label, in_file=found)

    def _date(self, address: str, label: str) -> date | None:
        try:
            return to_date(self.cells.get(address))
        except ValueError:
            self._bad_cell(address, label, f'Ô {address}: "{text(self.cells.get(address))}" không phải ngày. ({label})')
            return None

    def _text(self, address: str) -> str:
        return text(self.cells.get(address))

    def read(self, grid: ExcelGrid) -> tuple[ImportedSheet, list[str]]:
        """BR-127 + BR-128: the file in the words of the app, and the errors of the cells themselves (BR-129)."""
        plant = self.template(grid)
        self.cells, self.errors = grid.cells, []
        self.items, self.header_notes, self.bad_prices = [], [], {}
        header = self.header()
        imported = ImportedSheet(
            template=plant,
            header=header,
            yarns=self.yarns(),
            twists=self.twists(),
            cones=[
                FileCone(count=self._text(f"G{r}"), quantity_kg=self._num(f"J{r}", "Cone"))
                for r in CONE_ROWS
                if self._text(f"G{r}") or self._num(f"J{r}", "Cone")
            ],  # fmt: skip
            weaving=self.weaving(),
            hcm=self.hcm() if plant == DyePlant.HCM else HcmDyeingInput(),
            tcdn=self.tcdn() if plant == DyePlant.TCDN else TcdnDyeingInput(),
            price=self.price(plant),
            params=self.params(plant),
            results=self.results(plant),
        )
        return imported, list(dict.fromkeys(self.errors))

    def header(self) -> FileHeader:
        values: dict[str, Any] = {}
        for field, (address, label) in HEADER.items():
            if field in ("greige_buy_price", "order_meters", "exchange_rate"):
                values[field] = self._num(address, label)
            elif field in ("delivery_date", "costing_date"):
                values[field] = self._date(address, label)
            else:
                values[field] = self._text(address)
        for field in REQUIRED:
            address, label = HEADER[field]
            if values[field] in ("", None) and not (self.draft and field in CHOSEN):
                self.errors.append(f"Ô {address} ({label}): vui lòng nhập {label.lower()}.")
        meters = values["order_meters"]
        if meters is not None and meters <= 0 and self.draft:
            values["order_meters"] = None
        elif meters is not None and meters <= 0:
            self.errors.append(f"Ô {HEADER['order_meters'][0]} (Số Lượng (Mét)): số mét phải lớn hơn 0.")
        values["tcfno"] = values["tcfno"].upper()
        return FileHeader(**values)

    def yarns(self) -> list[FileYarn]:
        lines = []
        for direction, rows in YARN_ROWS.items():
            for row in rows:
                name = self._text(f"D{row}")
                if not name:
                    continue
                tax = _round(self._num(f"N{row}", "Thuế (%)"), 6)  # BR-128 b, BR-160 (2026-12-08)
                if tax is not None and not ZERO <= tax < 1 and self.draft:
                    self._item(AdjustKind.BAD_CELL, cell=f"N{row}", label=f"Thuế (%) của sợi {name}", in_file=fmt(tax, True))
                elif tax is not None and not ZERO <= tax < 1:
                    self.errors.append(f"Ô N{row}: thuế (%) của sợi {name} phải từ 0 đến dưới 100.")
                lines.append(
                    FileYarn(
                        direction=direction,
                        row=row,
                        name=name,
                        price=_round(self._num(f"E{row}", "Giá sợi"), 2),
                        ratio=_round(self._num(f"F{row}", "Tỷ lệ"), 6),
                        waste_rate=_round(self._num(f"K{row}", "Sợi cặn"), 6),
                        tax_rate=tax,
                        twisted=self._num(f"O{row}", "Se") == 1,
                        sized=self._num(f"P{row}", "Hồ") == 1,
                    )  # fmt: skip
                )
        return lines

    def twists(self) -> list[FileTwist]:
        lines = []
        for direction, rows in TWIST_ROWS.items():
            for row in rows:
                count, qty = self._text(f"H{row}"), self._num(f"J{row}", "SL Se")
                if not count and not qty:
                    continue
                twist = self._num(f"I{row}", "Độ săn")
                lines.append(FileTwist(direction=direction, row=row, fiber_system=self._text(f"G{row}"), count=count,
                                       twist=int(twist) if twist is not None else None, quantity_kg=qty))  # fmt: skip
        return lines

    def weaving(self) -> WeavingInput:
        band = self._text("G72")
        return WeavingInput(
            size_material=self._text("G70"),
            warping_band=band if band in ("Có", "Không") else "",
            twist_outsourcing_qty=self._num("J69", "SL gia công Se"),
            twist_outsourcing_price=self._num("K69", "Gia công Se"),
            size_outsourcing_price=self._num("K71", "Gia công Hồ"),
            weaving_outsourcing_price=self._num("K77", "Gia công Dệt"),
            other_outsourcing_price=self._num("K78", "Chi phí gia công khác"),
        )

    def _blend(self) -> list[Decimal]:
        return [self._num(f"Q{r}", "Tỷ trọng") or ZERO for r in range(85, 90)]

    def _extra(self, plant: DyePlant, row: int) -> ExtraCost | None:
        name = self._text(f"D{row}")
        values = {item: self._num(f"{col}{row}", "Chi phí phát sinh") or ZERO
                  for item, col in zip(ITEMS, EXTRA_COLUMNS[plant], strict=True)}  # fmt: skip
        items = CostItems(**values)
        if not name and items.total == 0:
            return None
        return ExtraCost(name=name, items=items)

    def hcm(self) -> HcmDyeingInput:
        width = self._num("J88", "Khổ")
        return HcmDyeingInput(
            dye_material=self._text("D88"),
            color_level=self._text("F88"),
            blend_ratios=self._blend(),
            width_type=int(width) if width in (1, 2, 3) else 1,
            dye_loss_rate=self._num("E91", "Tiêu hao nhuộm"),
            special_stages=[self._text(f"D{r}") for r in range(92, 99) if self._text(f"D{r}")],
            special_features=[self._text(f"D{r}") for r in range(99, 105) if self._text(f"D{r}")],
            special_costs=[
                NamedCost(name=self._text(f"D{r}"), amount=self._num(f"F{r}", "Chi phí đặc biệt"))
                for r in (105, 106)
                if self._text(f"D{r}") or self._num(f"F{r}", "")
            ],  # fmt: skip
            extra_cost=self._extra(DyePlant.HCM, 107),
            outsourcing_lines=[
                NamedCost(name=self._text(f"D{r}"), amount=self._num(f"F{r}", "Gia công"))
                for r in (108, 109)
                if self._text(f"D{r}") or self._num(f"F{r}", "")
            ],  # fmt: skip
        )

    def tcdn(self) -> TcdnDyeingInput:
        extra = self._extra(DyePlant.TCDN, 111)
        kind = self._text("AD111")
        return TcdnDyeingInput(
            dye_material=self._text("D86"),
            color_level=self._text("G86"),
            blend_ratios=self._blend(),
            special_dye=self._text("D87"),
            special_dye_chemical_price=self._num("E87", "Giá hóa chất phẩm nhuộm"),
            wr_chemical=self._text("E91"),
            extra_stages=[
                TcdnStageInput(name=self._text(f"D{r}"), chemical_price=self._num(f"E{r}", "Giá hóa chất"))
                for r in range(92, 104)
                if self._text(f"D{r}")
            ],  # fmt: skip
            special_features=[
                NamedCost(name=self._text(f"D{r}"), amount=self._num(f"E{r}", "Giá hóa chất"))
                for r in range(105, 111)
                if self._text(f"D{r}")
            ],  # fmt: skip
            extra_cost=extra,
            extra_cost_type=(
                ExtraCostType.DYEING if key(kind) == key(ExtraCostType.DYEING.value) else ExtraCostType.PARTIAL
            )
            if extra is not None and kind
            else None,  # fmt: skip
            # fix 2026-12-07: the loss of the extra process is the file's "Tiêu Hao Nhuộm" E41 (BR-17), not F90
            extra_cost_loss_rate=self._num("E41", "Tiêu hao nhuộm") if extra is not None else None,
            outsourcing_lines=[
                TcdnOutsourcing(
                    name=self._text(f"D{r}"),
                    amount=self._num(f"G{r}", "Gia công ngoài"),
                    loss_rate=self._num(f"F{r}", "Tiêu hao gia công"),
                )
                for r in (112, 113)
                if self._text(f"D{r}") or self._num(f"G{r}", "")
            ],  # fmt: skip
        )

    def price(self, plant: DyePlant) -> PriceInput:
        cells = PRICE_CELLS[plant]
        vnd, usd = self._num(f"F{cells['sell']}", "Giá bán"), self._num(f"G{cells['sell']}", "Giá bán USD")
        lines = []
        for row in cells["lines"]:
            name, amount = self._text(f"J{row}"), self._num(f"K{row}", "Chi phí vào giá vốn")
            if amount:
                lines.append(CogsLine(name=name, amount=amount, note=self._text(f"L{row}")))
        vnd, usd = vnd or None, usd or None  # 0 = not typed (the USD cell is a formula of the VND one)
        return PriceInput(
            sell_price_currency=Currency.VND if vnd is not None or usd is None else Currency.USD,
            sell_price_input=vnd if vnd is not None else usd,
            cogs_extra_lines=lines[:MAX_COGS_LINES],
            commission=self._num(f"F{cells['commission']}", "Commission") or ZERO,
            freight_insurance=self._num(f"F{cells['freight']}", "Vận chuyển và bảo hiểm") or ZERO,
            interest_cost=self._num(f"F{cells['interest']}", "Lãi vay") or ZERO,
        )

    def params(self, plant: DyePlant) -> dict[str, Decimal]:
        cells = PRICE_CELLS[plant]
        found = {
            "yarn_waste_price": self._num("L41", "Giá thanh lý sợi cặn"),
            "bc_fabric_price": self._num("L43", "Giá thanh lý TP B, C"),
            APPLIED_GREIGE_BC: self._num("E43", "% mộc B, C"),
            APPLIED_FINISHED_BC: self._num("H43", "% thành phẩm B, C"),
            "sa_rate": self._num(f"H{cells['sa']}", "S&A"),
            "vat_rate": self._num(f"H{cells['vat']}", "VAT"),
        }
        return {code: value for code, value in found.items() if value is not None}

    def _under(self, row: int, label: str) -> Decimal | None:
        """The VND value (row 11) of the column whose header (row 8 / 9) is ``label``."""
        wanted = key(label)
        for address, value in self.cells.items():
            if _row(address) == row and key(value) == wanted:
                try:
                    return decimal(self.cells.get(f"{_column(address)}11"))
                except ValueError:
                    return None
        return None

    def results(self, plant: DyePlant) -> dict[str, Decimal | None]:
        cells = PRICE_CELLS[plant]

        def value(address: str) -> Decimal | None:
            try:
                return decimal(self.cells.get(address))
            except ValueError:
                return None

        return {
            PART_YARN: self._under(8, "CP Sợi + Tiêu Hao"),
            PART_TWIST: self._under(9, "CM Se"),
            PART_WEAVING: self._under(9, "CM Dệt"),
            PART_DYEING: value("K84"),
            PART_COGS: value(f"F{cells['cogs']}"),
            PART_SELL: value(f"F{cells['sell']}"),
            PART_GP: value(f"F{cells['gp']}"),
        }

    # ---- BR-129: lists and masters -------------------------------------------------------------------------------
    def _pick(self, value: str, options: list[str] | tuple[str, ...], address: str, list_name: str) -> str:
        if not value:
            return ""
        found = next((o for o in options if key(o) == key(value)), None)
        if found is None and self.draft:
            if list_name not in HEADER_LISTS:  # those are chosen on the upload box
                self._item(AdjustKind.NOT_IN_LIST, cell=address, label=list_name, in_file=value)
            return ""
        if found is None:
            self.errors.append(f'Ô {address}: "{value}" không có trong danh sách {list_name}.')
            return value
        return found

    @staticmethod
    def needs_text(needs: list[str]) -> str:
        return ", ".join(CHOSEN[field] for field in needs)

    def with_choices(self, imported: ImportedSheet, choice: HeaderChoice) -> ImportedSheet:
        """BR-245 / BR-242: what sales chose on the upload box wins; "Mộc" + "Gia Công" is a weaving job."""
        h = imported.header
        update: dict[str, Any] = {}
        for field, label in CHOSEN.items():
            mine, theirs = getattr(choice, field), getattr(h, field)
            if not mine or mine == theirs:
                continue
            update[field] = mine
            if theirs:
                shown = [fmt(v) if isinstance(v, Decimal) else str(v) for v in (theirs, mine)]
                self.header_notes.append(Anomaly(group=G_HEADER, content=f"Sales chọn lại {label}", in_file=shown[0],
                                                 app_value=shown[1]))  # fmt: skip
        read = h.model_copy(update=update)
        job = key(read.sale_form) == key(SaleForm.GREIGE.value) and key(read.order_type) == key(OrderType.OUTSOURCE.value)
        if job and not choice.sale_form:
            read = read.model_copy(update={"sale_form": SaleForm.WEAVING_JOB.value})
            self.header_notes.append(Anomaly(group=G_HEADER, content=WEAVING_JOB_READ, in_file=h.sale_form,
                                             app_value=SaleForm.WEAVING_JOB.value))  # fmt: skip
        return imported.model_copy(update={"header": read})

    def file_snapshot(self, imported: ImportedSheet, code: str) -> FabricSnapshot:
        """BR-242: a code the app does not have yet: specs of I9:J13 and yarns of the file, until SO / PD enter it."""
        specs: dict[str, Decimal] = {}
        for column, side in (("I", "greige"), ("J", "finished")):
            for row, name in SPEC_ROWS:
                try:
                    value = decimal(self.cells.get(f"{column}{row}"))
                except ValueError:
                    value = None
                if value:
                    specs[f"{side}_{name}"] = value
        yarns: list[FabricYarn] = []
        for direction in YarnDirection:
            mine = [f for f in imported.yarns if f.direction == direction]
            yarns += [
                FabricYarn(direction=direction, seq=seq, yarn_name=f.name, raw_yarn_name=f.name,
                           rate=min(max((f.ratio or ZERO) * HUNDRED, ZERO), HUNDRED),
                           twist_tpm=FabricBusiness().twist_of(f.name))
                for seq, f in enumerate(mine, 1)
            ]  # fmt: skip
        self._item(AdjustKind.NEW_FABRIC, cell=HEADER["tcfno"][0], label="mã vải", in_file=code)
        return FabricSnapshot(tcfno=code, fabric_name=f"{code} (theo file Excel)", specs=FabricSpecs(**specs), yarns=yarns)

    def check(
        self,
        imported: ImportedSheet,
        customers: list[str],
        snapshot: FabricSnapshot | None,
        tables: NormTables | None,
        chosen: str = "",
    ) -> tuple[ImportedSheet, list[str]]:
        """BR-129: values of the lists, the customer, the fabric code and its yarns. Returns the file with the
        values written like the lists of the app. BR-161 (2026-12-08): a customer the app cannot use (empty, not in
        the list, several names) is no error: ``customer_missing`` is set and the customer sales chose is used."""
        self.errors, self.notes = [], []
        self.customer_problem, self.customer_missing = "", False
        h = imported.header
        customer = self.customer(h.customer_name, customers) if h.customer_name else ""
        picked = chosen if chosen in customers else ""
        if not customer:
            self.customer_missing = True
            if picked and h.customer_name:
                self.notes.append(Anomaly(group=G_CUSTOMER, content=self.customer_problem or CUSTOMER_NOT_FOUND,
                                          in_file=h.customer_name, app_value=picked))  # fmt: skip
        customer = picked or customer  # BR-161: the customer sales chose wins
        header = h.model_copy(update={
            "customer_name": customer,
            "market": self._pick(h.market, [m.value for m in Market], "H4", "thị trường"),
            "order_type": self._pick(h.order_type, [o.value for o in OrderType], "L4", "loại đơn hàng"),
            "sale_form": self._pick(h.sale_form, [s.value for s in SaleForm], "H5", "hình thức bán"),
        })  # fmt: skip
        if h.tcfno and snapshot is None:
            self.errors.append(f"Mã vải {h.tcfno} chưa có trong dữ liệu gốc. Liên hệ SO hoặc PD nhập nhanh mã này.")
        if snapshot is not None and not _no_yarn(header.sale_form):  # BR-194 (c): the yarn table is not read
            self._check_yarns(imported.yarns, snapshot, header.sale_form != SaleForm.WEAVING_JOB.value)  # BR-194 (b)
        imported = imported.model_copy(update={"header": header})
        if tables is not None:
            imported = self._check_lists(imported, tables)
        return imported, list(dict.fromkeys(self.errors))

    def customer(self, name: str, customers: list[str]) -> str:
        """BR-129: the customer of the list with the same name; fix 2026-12-03 (user choice 3a): else the only name of
        the list that holds the file name (no accents, no case: "Shikibo" -> "SHIKIBO GROUP"), noted as an anomaly;
        none or several -> error."""
        same = next((c for c in customers if key(c) == key(name)), "")
        if same:
            return same
        wanted = strip_accents(key(name))
        holding = [c for c in customers if wanted in strip_accents(key(c))]
        if len(holding) == 1:
            self.notes.append(Anomaly(group=G_CUSTOMER, content="Tên khách hàng trong file lấy theo danh mục",
                                      in_file=name, app_value=holding[0]))  # fmt: skip
            return holding[0]
        # BR-161 (2026-12-08): before, both were errors; now sales choose the customer on the screen
        self.customer_problem = CUSTOMER_MANY if holding else CUSTOMER_NOT_FOUND
        return ""

    def _app_lines(self, snapshot: FabricSnapshot) -> list[tuple[YarnDirection, str, str, Decimal]]:
        return [(y.direction, y.raw_yarn_name or y.yarn_name, y.yarn_name, y.ratio) for y in snapshot.yarns]

    def pair_yarns(self, lines: list[YarnLine], files: list[FileYarn]) -> dict[tuple[YarnDirection, int], FileYarn]:
        """BR-128 b: app line -> file line of the same direction and name; a name used twice (same yarn, two
        twists) is paired in table order (fix 2026-12-02 after the DT T10 files)."""
        found = self.match_yarns([(x.direction, x.yarn_name, x.source_yarn_name) for x in lines], files)
        return {(lines[i].direction, lines[i].seq): files[j] for i, j in found.items()}

    def match_yarns(self, apps: list[tuple[YarnDirection, str, str]], files: list[FileYarn]) -> dict[int, int]:
        """BR-235: app line -> file line of the same direction. Same names first, then names that differ by twist, dashes
        or the spelling of carbon, then the names SO joined; a name used twice is paired in table order."""
        found: dict[int, int] = {}
        for same in (name_key, yarn_core, self.names.canon):
            for i, (direction, name, source) in enumerate(apps):
                wanted = {same(name), same(source)} - {""}
                if i in found:
                    continue
                j = next((j for j, f in enumerate(files) if j not in found.values() and f.direction == direction
                          and same(f.name) in wanted), None)  # fmt: skip
                if j is not None:
                    found[i] = j
        return found

    def _check_yarns(self, files: list[FileYarn], snapshot: FabricSnapshot, need_price: bool = True) -> None:
        """BR-129: the yarns of the file = the yarns of the fabric code (same direction, same name); BR-194
        (2026-12-18): a price only where the sale form charges the yarn (``need_price``). In a draft (BR-242) every
        difference is an item to adjust."""
        code = snapshot.tcfno
        every = self._app_lines(snapshot)
        found = self.match_yarns([(d, name, source) for d, name, source, _ in every], files)
        self.unmatched = ([(f.direction, f.name) for j, f in enumerate(files) if j not in found.values()],
                          [(a[0], a[1]) for i, a in enumerate(every) if i not in found])  # fmt: skip
        for direction in (YarnDirection.WARP, YarnDirection.WEFT):
            for i, (side, name, _, ratio) in enumerate(every):
                if side != direction:
                    continue
                if i not in found:
                    if self.draft:
                        self._item(AdjustKind.MISSING_YARN, direction=direction, yarn_name=name, label="tên sợi")
                    else:
                        self.errors.append(
                            f'Dòng sợi {direction.value}: mã vải {code} có sợi "{name}" nhưng file không có.'
                        )
                    continue
                f = files[found[i]]
                if need_price and ratio > 0 and not f.price:
                    if self.draft:
                        self._item(AdjustKind.NO_PRICE, cell=f"E{f.row}", direction=direction, yarn_name=name,
                                   label="giá sợi", in_file=self.bad_prices.get(f.row, ""))  # fmt: skip
                    else:
                        self.errors.append(f'Ô E{f.row}: sợi "{f.name}" chưa có giá.')
            for j, f in enumerate(files):
                if f.direction != direction or j in found.values():
                    continue
                if self.draft:
                    self._item(AdjustKind.FILE_YARN, cell=f"D{f.row}", direction=direction, in_file=f.name,
                               label="tên sợi", price=f.price, tax_rate=_rate(f.tax_rate),
                               waste_rate=_rate(f.waste_rate))  # fmt: skip
                else:
                    self.errors.append(
                        f'Dòng sợi {direction.value}: file có "{f.name}" (dòng {f.row}) nhưng mã vải {code} không có sợi này.'
                    )

    def suggestions(self, pairs: list[YarnNamePair]) -> list[NameSuggestion]:
        """BR-236: the names left on both sides with the same counts and ply."""
        rows, left = [], list(self.unmatched[1])
        for direction, file_name in self.unmatched[0]:
            counts = yarn_counts(file_name)
            app = next((x for x in left if counts and x[0] == direction and yarn_counts(x[1]) == counts), None)
            if app is None:
                continue
            left.remove(app)
            sent = max((p for p in pairs if p.joins(file_name, app[1])), key=lambda p: p.updated_at, default=None)
            rows.append(NameSuggestion(direction=direction, file_name=file_name, app_name=app[1],
                                       status=sent.status if sent else None, reason=sent.reason if sent else ""))  # fmt: skip
        return rows

    def _check_lists(self, imported: ImportedSheet, tables: NormTables) -> ImportedSheet:
        lookup = NormLookupBusiness(tables)
        size_options = lookup.list_values(LIST_SIZE_MATERIALS) or [n.material for n in tables.size_norms]
        weaving = imported.weaving.model_copy(
            update={"size_material": self._pick(imported.weaving.size_material, size_options, "G70", "nguyên liệu hồ")}
        )
        imported = imported.model_copy(update={"weaving": weaving})
        if imported.header.sale_form in [s.value for s in NO_DYEING_FORMS]:
            return imported
        if imported.template == DyePlant.HCM:
            d = imported.hcm
            stages = lookup.list_values(LIST_HCM_STAGES) or [s.name for s in tables.hcm_stages]
            features = lookup.list_values(LIST_HCM_FEATURES) or [f.feature for f in tables.hcm_features]
            hcm = d.model_copy(update={
                "dye_material": self._pick(d.dye_material, HCM_MATERIALS, "D88", "nguyên liệu nhuộm"),
                "color_level": self._pick(d.color_level, [*HCM_COLORS, BLENDED], "F88", "cấp màu"),
                "special_stages": [x for i, s in enumerate(d.special_stages)
                                   if (x := self._pick(s, stages, f"D{92 + i}", "công đoạn đặc biệt"))],
                "special_features": [x for i, s in enumerate(d.special_features)
                                     if (x := self._pick(s, features, f"D{99 + i}", "tính năng đặc biệt"))],
            })  # fmt: skip
            return imported.model_copy(update={"hcm": hcm})
        d = imported.tcdn
        stages = [p.code for p in tables.tcdn_processes if not p.code.startswith(TCDN_STANDARD_PREFIX)]
        tcdn = d.model_copy(update={
            "dye_material": self._pick(d.dye_material, TCDN_MATERIALS, "D86", "nguyên liệu nhuộm"),
            "color_level": self._pick(d.color_level, [*TCDN_COLORS, TCDN_COLOR_ALL, BLENDED], "G86", "cấp màu"),
            "special_dye": self._pick(d.special_dye, lookup.list_values(LIST_SPECIAL_DYES), "D87", "phẩm nhuộm đặc biệt"),
            "wr_chemical": self._pick(d.wr_chemical, lookup.list_values(LIST_WR), "E91", "hóa chất WR"),
            "extra_stages": [s.model_copy(update={"name": x}) for i, s in enumerate(d.extra_stages)
                             if (x := self._pick(s.name, stages, f"D{92 + i}", "công đoạn TCDN"))],
        })  # fmt: skip
        return imported.model_copy(update={"tcdn": tcdn})

    # ---- UC-69 / UC-70: the whole check + calculation ----------------------------------------------------------------
    def prepare(
        self,
        imported: ImportedSheet,
        data: CostingData,
        customers: list[str],
        rows: list[ProcessRefRow],
        sales: tuple[str, str, str],
        price_type: PriceType,
        today: date,
        chosen: str = "",
        choice: HeaderChoice | None = None,
    ) -> ImportOutcome:
        """BR-129 checks, then a draft costsheet like UC-15 + UC-16 with the cells of the file (BR-128), the
        comparison (BR-130) and the anomalies (BR-131). Nothing is stored here."""
        fabric_biz, costing = FabricBusiness(), CostsheetBusiness()
        self.names = data.yarn_names  # BR-235
        imported = self.with_choices(imported, choice or HeaderChoice())
        fabric, source_note, mismatch = self.source_for(imported, data)  # BR-234 (2026-12-30)
        snapshot = fabric_biz.snapshot(fabric) if fabric is not None else None
        code = imported.header.tcfno
        if snapshot is None and self.draft and code and fabric_biz.code_check(code).ok:  # BR-242
            snapshot = self.file_snapshot(imported, fabric_biz.clean_code(code)[0])
        day = imported.header.costing_date or today
        tables: NormTables | None = None
        errors: list[str] = []
        try:
            tables = costing.norm_set_on(data, day).tables
            costing.rate_on(data, day)
        except AppError as exc:
            errors.append(exc.message)
        imported, found = self.check(imported, customers, snapshot, tables, chosen)
        if mismatch:
            self.notes.append(Anomaly(group=G_SOURCE, content=source_note))
        errors = list(dict.fromkeys(found + errors))
        missing = self.customer_missing
        h = imported.header
        needs = [field for field in CHOSEN if self.draft and not getattr(h, field)]
        extra: dict[str, Any] = {"needs": needs, "adjustments": self.items,
                                 "suggestions": self.suggestions(data.yarn_pairs)}  # fmt: skip
        if errors or needs or snapshot is None or tables is None:
            return ImportOutcome(imported=imported, errors=errors, customer_missing=missing, **extra)
        username, name, team = sales
        sheet = Costsheet(
            costsheet_no=DRAFT_NUMBER, dye_plant=imported.template, customer_name=h.customer_name,
            market=Market(h.market), order_type=OrderType(h.order_type), style=h.style[:100],
            sale_form=SaleForm(h.sale_form), greige_buy_price=h.greige_buy_price, delivery_date=h.delivery_date,
            sales_username=username, sales_name=name, team=team, costing_date=day, tcfno=snapshot.tcfno,
            order_meters=h.order_meters, price_type=price_type, fabric_snapshot=snapshot,
            fabric_source_note=source_note,
            yarn_lines=HintBusiness().build_yarn_lines(snapshot), created_by=username, adjustments=self.items,
        )  # fmt: skip
        sheet = costing.recalculate(self.apply(sheet, imported), data, today)
        values = costing.parameter_set_on(data, day).values
        defaults = self.param_defaults(values, sheet.result.applied_parameters)
        wanted = self.overrides(imported, values, sheet.result.applied_parameters)
        if wanted:
            sheet = costing.recalculate(sheet, data, today, wanted)
        compare = self.compare(imported, sheet)
        hint = None
        material = sheet.tcdn_dyeing.dye_material  # no dyeing material: no standard chain to leave out -> no check
        if imported.template == DyePlant.TCDN and sheet.sale_form not in NO_DYEING_FORMS and material:
            lookup = NormLookupBusiness(tables)
            standard = lookup.tcdn_standard_processes().get(sheet.tcdn_dyeing.dye_material, "")
            options = [p.code for p in tables.tcdn_processes if not p.code.startswith(TCDN_STANDARD_PREFIX)]
            hint = self.stage_hint(rows, sheet.tcfno, standard, options)
        anomalies = self.header_notes + self.notes + self.anomalies(imported, sheet, defaults, compare, hint)
        return ImportOutcome(
            imported=imported, sheet=sheet, compare=compare, anomalies=anomalies, customer_missing=missing, **extra
        )

    def source_for(self, imported: ImportedSheet, data: CostingData) -> tuple[Fabric | None, str, bool]:
        """BR-234 (2026-12-30): the source of BR-231; when the yarns of the file have to be the yarns of the code
        (BR-129) and only match Peace, Peace is used (True = noted as an anomaly)."""
        if data.fabrics is None:
            return data.fabric, "", False
        sale_form = next((s for s in SaleForm if key(s.value) == key(imported.header.sale_form)), None)
        standard = data.standard(sale_form)
        choice = FabricSourceBusiness().choose(data.fabrics, sale_form, standard=standard)
        if standard is not None and standard.source is not None:  # BR-241 a: the file does not change the source
            return choice.fabric, choice.note, False
        peace = data.fabrics.of(FabricSource.PEACE)
        if (
            choice.fabric.source == FabricSource.WFX
            and peace is not None
            and sale_form not in NO_WEAVING_FORMS
        ):
            mine, theirs = (self._differences(imported.yarns, f) for f in (choice.fabric, peace))
            if theirs < mine:  # BR-241 b: the source with the fewest yarns apart
                return peace, SOURCE_CLOSER if theirs else SOURCE_BY_YARN, True
        return choice.fabric, choice.note, False

    def _differences(self, files: list[FileYarn], fabric: Fabric) -> int:
        """Yarn names of the file and of the code without a partner (BR-235), prices aside."""
        lines = self._app_lines(FabricBusiness().snapshot(fabric))
        found = self.match_yarns([(d, name, source) for d, name, source, _ in lines], files)
        return len(files) + len(lines) - 2 * len(found)

    # ---- BR-128: apply to a new costsheet --------------------------------------------------------------------------
    def apply(self, sheet: Costsheet, imported: ImportedSheet) -> Costsheet:
        """BR-128: the yarn lines of the app keep their Se / Hồ ticks (app decision, BR-128 c) and get price + waste of
        the file; Se and cone tables are left empty so the app suggests them (BR-86, BR-100)."""
        day = sheet.costing_date
        lines = []
        pairs = self.pair_yarns(sheet.yarn_lines, _file_yarns(imported))  # BR-194 (c)
        for line in sheet.yarn_lines:
            f = pairs.get((line.direction, line.seq))
            if f is None:  # BR-242 (2026-12-31): the price sales type here is in VND like the rest of the file
                vnd = {"price_currency": Currency.VND} if self.draft else {}
                lines.append(line.model_copy(update=vnd))
                continue
            waste, tax = _rate(f.waste_rate), _rate(f.tax_rate)  # BR-160
            lines.append(line.model_copy(update={"price_currency": Currency.VND, "price_input": f.price,
                                                 "price_entered_on": day, "waste_rate": waste,
                                                 "tax_rate": tax}))  # fmt: skip
        h = imported.header
        note = f"PO: {h.po_no}" if h.po_no else ""
        return sheet.model_copy(
            update={
                "yarn_lines": lines,
                "weaving": imported.weaving,
                "hcm_dyeing": imported.hcm,
                "tcdn_dyeing": imported.tcdn,
                "price": imported.price,
                "note": note,
            }
        )

    def overrides(
        self, imported: ImportedSheet, values: ParameterValues, applied: list[AppliedParameter]
    ) -> dict[str, Decimal]:
        """BR-128 d: parameters of the file that differ from the parameter set (or from the table value of this
        costsheet for % B/C) are kept as sales overrides (4.18)."""
        defaults = self.param_defaults(values, applied)
        return {code: value for code, value in imported.params.items()
                if code in defaults and defaults[code] is not None and value != defaults[code]}  # fmt: skip

    def param_defaults(self, values: ParameterValues, applied: list[AppliedParameter]) -> dict[str, Decimal | None]:
        found: dict[str, Decimal | None] = {code: values.get(code) for code in PARAM_LABELS if code not in
                                            (APPLIED_GREIGE_BC, APPLIED_FINISHED_BC)}  # fmt: skip
        for code in (APPLIED_GREIGE_BC, APPLIED_FINISHED_BC):
            found[code] = next((a.default_value for a in applied if a.code == code), None)
        return found

    # ---- BR-130 -----------------------------------------------------------------------------------------------------
    def app_parts(self, sheet: Costsheet) -> dict[str, Decimal | None]:
        r = sheet.result
        meters = sheet.order_meters or ZERO
        good_greige = r.greige_meters * (1 - r.greige_bc_rate)  # Excel U10 = M39 / (E47 x (1 - E43)): đ/m mộc đạt
        items = {row.stage: row.items.total for row in r.cost_items}
        return {
            PART_YARN: r.yarn_total / good_greige if good_greige else None,
            PART_TWIST: items.get("Se"),
            PART_WEAVING: items.get("Dệt"),
            PART_DYEING: r.dyeing_total / meters if meters else None,
            PART_COGS: r.cogs_vnd,
            PART_SELL: r.sell_price_vnd,
            PART_GP: r.gp_pct,
        }

    def compare(self, imported: ImportedSheet, sheet: Costsheet) -> list[CompareRow]:
        """BR-130: Excel vs app, đ/m (GP % in percent), more than 1 % apart is flagged."""
        app = self.app_parts(sheet)
        rows = []
        for part in PARTS:
            excel, mine = imported.results.get(part), app.get(part)
            percent = part == PART_GP
            diff = mine - excel if excel is not None and mine is not None else None
            if percent:
                pct = diff * HUNDRED if diff is not None else None  # percentage points
                flagged = pct is not None and abs(pct) > FLAG_PCT
            else:
                pct = _pct_gap(excel, mine)
                flagged = pct is not None and abs(pct) > FLAG_PCT
            rows.append(CompareRow(part=part, excel=excel, app=mine, difference=diff, flagged=flagged,
                                   difference_pct=pct.quantize(Decimal("0.01")) if pct is not None else None,
                                   is_percent=percent))  # fmt: skip
        return rows

    # ---- BR-131 -----------------------------------------------------------------------------------------------------
    def anomalies(
        self,
        imported: ImportedSheet,
        sheet: Costsheet,
        defaults: dict[str, Decimal | None],
        compare: list[CompareRow],
        stage_hint: list[str] | None,
    ) -> list[Anomaly]:
        found: list[Anomaly] = []
        found += self._tick_anomalies(imported, sheet)
        found += self._twist_anomalies(imported.twists, sheet)
        found += self._cone_anomalies(imported.cones, sheet)
        rate = imported.header.exchange_rate
        if rate is not None and abs(rate - sheet.exchange_rate) > RATE_GAP:
            found.append(Anomaly(group=G_RATE, content=f"Tỷ giá tháng {sheet.costing_date:%m/%Y}", in_file=fmt(rate),
                                 app_value=fmt(sheet.exchange_rate)))  # fmt: skip
        for code, value in imported.params.items():
            default = defaults.get(code)
            if default is not None and value != default:
                label, percent = PARAM_LABELS[code]
                found.append(Anomaly(group=G_PARAM, content=f"{label}: phiếu dùng số của file",
                                     in_file=fmt(value, percent), app_value=fmt(default, percent)))  # fmt: skip
        if stage_hint is not None:
            found += self._stage_anomalies(file_stages(imported.tcdn), stage_hint)  # fix 2026-12-18: + WR (E91)
        for row in compare:
            if row.flagged:
                found.append(Anomaly(group=G_PRICE, content=f"{row.part} lệch {fmt(row.difference_pct)}"
                                     f"{' điểm %' if row.is_percent else '%'}",
                                     in_file=fmt(row.excel, row.is_percent), app_value=fmt(row.app, row.is_percent)))  # fmt: skip
        return found

    def _tick_anomalies(self, imported: ImportedSheet, sheet: Costsheet) -> list[Anomaly]:
        found = []
        pairs = self.pair_yarns(sheet.yarn_lines, _file_yarns(imported))  # BR-194 (c)
        for line in sheet.yarn_lines:
            f = pairs.get((line.direction, line.seq))
            if f is None:
                continue
            label = f"Sợi {line.yarn_name} ({'dọc' if line.direction == YarnDirection.WARP else 'ngang'})"
            if f.twisted != line.is_twisted:
                found.append(Anomaly(group=G_TWIST_TICK, content=label, in_file=_yes(f.twisted),
                                     app_value=_yes(line.is_twisted)))  # fmt: skip
            if line.direction == YarnDirection.WARP and f.sized != line.is_sized:
                found.append(Anomaly(group=G_SIZE_TICK, content=label, in_file=_yes(f.sized),
                                     app_value=_yes(line.is_sized)))  # fmt: skip
            if f.ratio is not None and abs(f.ratio - line.ratio) > RATIO_GAP:
                found.append(Anomaly(group=G_RATIO, content=label, in_file=fmt(f.ratio, True),
                                     app_value=fmt(line.ratio, True)))  # fmt: skip
        return found

    def _twist_key(self, direction: str, count: str, twist: int | None) -> tuple[str, str, int | None]:
        return direction, self.counts.normalize(count), twist

    def _twist_anomalies(self, files: list[FileTwist], sheet: Costsheet) -> list[Anomaly]:
        apps = {self._twist_key(t.direction, t.count, t.twist): t.quantity_kg for t in sheet.twist_lines}
        mine = {self._twist_key(f.direction, f.count, f.twist): f.quantity_kg for f in files}
        found = []
        for k, qty in mine.items():
            label = f"Se {k[0].lower()} {k[1]} {k[2] or ''} T/M".replace("  ", " ")
            if k not in apps:
                found.append(Anomaly(group=G_TWIST, content=label, in_file=f"{fmt(qty)} kg", app_value="Không có"))
                continue
            gap = _pct_gap(qty, apps[k])
            if gap is not None and abs(gap) > QTY_PCT:
                found.append(Anomaly(group=G_TWIST, content=label, in_file=f"{fmt(qty)} kg",
                                     app_value=f"{fmt(apps[k])} kg"))  # fmt: skip
        for k, qty in apps.items():
            if k not in mine:
                label = f"Se {k[0].lower()} {k[1]} {k[2] or ''} T/M".replace("  ", " ")
                found.append(Anomaly(group=G_TWIST, content=label, in_file="Không có", app_value=f"{fmt(qty)} kg"))
        return found

    def _cone_anomalies(self, files: list[FileCone], sheet: Costsheet) -> list[Anomaly]:
        apps = {self.counts.normalize(c.count): c for c in sheet.weaving.cone_lines if c.count or c.quantity_kg}
        mine = {self.counts.normalize(c.count): c for c in files}
        found = []
        for k, cone in mine.items():
            if k not in apps:
                found.append(Anomaly(group=G_CONE, content=f"Cone {cone.count}", in_file=f"{fmt(cone.quantity_kg)} kg",
                                     app_value="Không có"))  # fmt: skip
                continue
            gap = _pct_gap(cone.quantity_kg, apps[k].quantity_kg)
            if gap is not None and abs(gap) > QTY_PCT:
                found.append(Anomaly(group=G_CONE, content=f"Cone {cone.count}", in_file=f"{fmt(cone.quantity_kg)} kg",
                                     app_value=f"{fmt(apps[k].quantity_kg)} kg"))  # fmt: skip
        for k, cone in apps.items():
            if k not in mine:
                found.append(Anomaly(group=G_CONE, content=f"Cone {cone.count}", in_file="Không có",
                                     app_value=f"{fmt(cone.quantity_kg)} kg"))  # fmt: skip
        return found

    def stage_hint(self, rows: list[ProcessRefRow], code: str, standard: str, options: list[str]) -> list[str] | None:
        """BR-131 g: the extra TCDN stages the plant process of the fabric code asks for (None = no process)."""
        business = ProcessRefBusiness()
        found = business.find(rows, code, "", True)
        if not found:
            return None
        result = business.suggest(found[0].process, standard, options, [], [], [], False)
        return [s.name for s in result.extra_stages]

    def _stage_anomalies(self, in_file: list[str], wanted: list[str]) -> list[Anomaly]:
        found = []
        left = [stage_key(s) for s in in_file]
        for name in wanted:
            k = stage_key(name)
            if k in left:
                left.remove(k)
            else:
                found.append(Anomaly(group=G_STAGE, content=f"Thiếu công đoạn {name} (theo quy trình ngành)",
                                     in_file="Không có", app_value=name))  # fmt: skip
        for name in in_file:
            if stage_key(name) in left:
                left.remove(stage_key(name))
                found.append(Anomaly(group=G_STAGE, content=f"Dư công đoạn {name} (quy trình ngành không có)",
                                     in_file=name, app_value="Không có"))  # fmt: skip
        return found


def _round(value: Decimal | None, places: int) -> Decimal | None:
    """Excel floats (53463.99999999999) -> the number sales typed."""
    if value is None:
        return None
    rounded = value.quantize(Decimal(1).scaleb(-places))
    return rounded.quantize(Decimal(1)) if rounded == rounded.to_integral() else rounded.normalize()


def _rate(value: Decimal | None) -> Decimal:
    return value if value is not None and ZERO <= value < 1 else ZERO


def _yes(value: bool) -> str:
    return "Có" if value else "Không"


def _row(address: str) -> int:
    digits = "".join(ch for ch in address if ch.isdigit())
    return int(digits) if digits else 0


def _column(address: str) -> str:
    return "".join(ch for ch in address if ch.isalpha())


def _no_yarn(sale_form: str | None) -> bool:
    """BR-194 (c) (2026-12-18): Vải Nhuộm / Gia công nhuộm have no yarn cost, the yarn table of the file is ignored."""
    return sale_form in [s.value for s in NO_WEAVING_FORMS]


def _file_yarns(imported: ImportedSheet) -> list[FileYarn]:
    """The yarn lines of the file the app uses (none for the sale forms of BR-194 c)."""
    return [] if _no_yarn(imported.header.sale_form) else imported.yarns


def file_stages(dyeing: TcdnDyeingInput) -> list[str]:
    """BR-131 g: the TCDN stages of the file. Fix 2026-12-18: a WR feature chosen in E91 ("NON-PFC (C0)"...) is the WR
    stage (the app costs WR from it), counted once even if WR is also written as a stage line."""
    names = [s.name for s in dyeing.extra_stages]
    if dyeing.wr_chemical and stage_key(WR_STAGE) not in [stage_key(n) for n in names]:
        names.append(WR_STAGE)
    return names
