"""4.31 (extension 2026-12-02): a costsheet created from the sales Excel costing file F-15 (BR-127..BR-131).

One new table (``CostsheetImport``); the costsheet itself is an ordinary costsheet (no field added to 4.11). The other
classes are what the app reads from the file before it decides anything (not stored)."""

from datetime import date
from decimal import Decimal
from typing import Any

from pydantic import Field

from backend.core.base import BaseEntity, BaseValueObject
from backend.features.woven_costing.models.adjustment import AdjustItem
from backend.features.woven_costing.models.costsheet import Costsheet
from backend.features.woven_costing.models.costsheet_input import (
    HcmDyeingInput,
    PriceInput,
    TcdnDyeingInput,
    WeavingInput,
)
from backend.features.woven_costing.models.enums import DyePlant, PriceType, YarnDirection, YarnPairStatus


class ExcelGrid(BaseValueObject):
    """The cells of sheet CostSheet: address ("D9") -> value (text, number, date; formula cells give their last
    calculated value). ``has_sheet`` False = the file has no sheet CostSheet."""

    file_name: str = ""
    has_sheet: bool = True
    cells: dict[str, Any] = Field(default_factory=dict)
    # fix 2026-12-03 (user choices 4a, 5a): the sheet read, the costing sheets found (title "BẢNG TÍNH GIÁ ĐƠN HÀNG
    # VẢI DỆT") and the title of every sheet (rows 1-2) to name a dyeing-job file
    sheet_name: str = ""
    sheet_options: list[str] = Field(default_factory=list)
    titles: dict[str, str] = Field(default_factory=dict)


class FileYarn(BaseValueObject):
    """One yarn row of the file (rows 21-38)."""

    direction: YarnDirection
    row: int
    name: str
    price: Decimal | None = None
    ratio: Decimal | None = None
    waste_rate: Decimal | None = None
    tax_rate: Decimal | None = None  # column N "Thuế (%)" of the 2026 12 08 templates (BR-160); None = 0
    twisted: bool = False
    sized: bool = False


class FileTwist(BaseValueObject):
    """One Se row of the file (rows 51-68)."""

    direction: str
    row: int
    fiber_system: str = ""
    count: str = ""
    twist: int | None = None
    quantity_kg: Decimal | None = None


class FileCone(BaseValueObject):
    count: str = ""
    quantity_kg: Decimal | None = None


class FileHeader(BaseValueObject):
    customer_name: str = ""
    market: str = ""
    order_type: str = ""
    po_no: str = ""
    style: str = ""
    sale_form: str = ""
    greige_buy_price: Decimal | None = None
    delivery_date: date | None = None
    costing_date: date | None = None
    tcfno: str = ""
    order_meters: Decimal | None = None
    exchange_rate: Decimal | None = None


class ImportedSheet(BaseValueObject):
    """BR-128: what the file says, in the words of the app (lists still unchecked against the masters)."""

    template: DyePlant
    header: FileHeader = Field(default_factory=FileHeader)
    yarns: list[FileYarn] = Field(default_factory=list)
    twists: list[FileTwist] = Field(default_factory=list)
    cones: list[FileCone] = Field(default_factory=list)
    weaving: WeavingInput = Field(default_factory=WeavingInput)
    hcm: HcmDyeingInput = Field(default_factory=HcmDyeingInput)
    tcdn: TcdnDyeingInput = Field(default_factory=TcdnDyeingInput)
    price: PriceInput = Field(default_factory=PriceInput)
    params: dict[str, Decimal] = Field(default_factory=dict)  # parameter code -> value in the file
    results: dict[str, Decimal | None] = Field(default_factory=dict)  # BR-130 part -> đ/m in the file


class CompareRow(BaseValueObject):
    """4.31a."""

    part: str
    excel: Decimal | None = None
    app: Decimal | None = None
    difference: Decimal | None = None
    difference_pct: Decimal | None = None
    flagged: bool = False
    is_percent: bool = False


class Anomaly(BaseValueObject):
    """4.31b."""

    group: str
    content: str
    in_file: str = ""
    app_value: str = ""


class HeaderChoice(BaseValueObject):
    """BR-242, BR-245 (2026-12-30): what sales chose on the upload box; empty = as in the file."""

    market: str = ""
    order_type: str = ""
    sale_form: str = ""
    order_meters: Decimal | None = None


class NameSuggestion(BaseValueObject):
    """BR-236: a yarn of the file and a yarn of the code with the same counts, maybe one yarn."""

    direction: YarnDirection
    file_name: str
    app_name: str
    status: YarnPairStatus | None = None  # already sent to SO
    reason: str = ""


class ImportOutcome(BaseValueObject):
    """UC-69 / UC-70: the file checked (``errors`` -> no costsheet) or the draft costsheet calculated."""

    imported: ImportedSheet
    errors: list[str] = Field(default_factory=list)
    sheet: Costsheet | None = None
    compare: list[CompareRow] = Field(default_factory=list)
    anomalies: list[Anomaly] = Field(default_factory=list)
    customer_missing: bool = False  # BR-161 (2026-12-08): the file customer cannot be used -> sales choose one
    needs: list[str] = Field(default_factory=list)  # BR-242: header fields sales must choose first
    adjustments: list[AdjustItem] = Field(default_factory=list)  # 4.45
    suggestions: list[NameSuggestion] = Field(default_factory=list)


class CostsheetImport(BaseEntity):
    """4.31 one costsheet created from a file."""

    costsheet_id: str
    costsheet_no: str
    version: int = 1
    file_name: str = ""
    template: DyePlant = DyePlant.HCM
    uploaded_by: str = ""
    uploaded_by_name: str = ""
    price_type: PriceType | None = None
    po_no: str = ""
    excel_exchange_rate: Decimal | None = None
    compare_rows: list[CompareRow] = Field(default_factory=list)
    anomalies: list[Anomaly] = Field(default_factory=list)
