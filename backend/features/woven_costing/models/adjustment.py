"""4.45 (2026-12-30, BR-242): what the sales file said and the app could not use, kept on the draft costsheet."""

from datetime import datetime
from decimal import Decimal
from uuid import uuid4

from pydantic import Field

from backend.core.base import BaseValueObject
from backend.features.woven_costing.models.enums import AdjustKind, YarnDirection

YARN_KINDS = (AdjustKind.FILE_YARN, AdjustKind.MISSING_YARN, AdjustKind.NO_PRICE)


class AdjustItem(BaseValueObject):
    id: str = Field(default_factory=lambda: uuid4().hex)
    kind: AdjustKind
    cell: str = ""  # cell of the file, "" = the file has nothing there
    label: str = ""  # what the cell is
    in_file: str = ""
    direction: YarnDirection | None = None
    yarn_name: str = ""  # MISSING_YARN / NO_PRICE: the yarn of the costsheet
    price: Decimal | None = None  # FILE_YARN: numbers of the yarn in the file, đ/kg
    tax_rate: Decimal | None = None
    waste_rate: Decimal | None = None
    done: bool = False
    action: str = ""
    done_by: str = ""
    done_at: datetime | None = None
