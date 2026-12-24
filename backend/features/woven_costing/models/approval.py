"""2026-12-24 approval tables: 4.19a the recorded confirmation, rows / filter / averages (BR-218..BR-221)."""

from datetime import datetime
from decimal import Decimal

from pydantic import Field

from backend.core.base import BaseValueObject

ZERO = Decimal(0)
GP_REASON_MAX = 500


class GpConfirmation(BaseValueObject):
    """4.19a: who confirmed the approval of a costsheet / job order whose GP% is below its threshold."""

    confirmed_by: str
    confirmed_by_name: str = ""
    confirmed_at: datetime
    gp_pct: Decimal
    gp_threshold: Decimal
    reason: str = Field(default="", max_length=GP_REASON_MAX)


class GpCheck(BaseValueObject):
    """BR-220 target: one costsheet / job order about to be approved."""

    label: str
    below: bool
    warned: bool | None = None  # None = approved without the warning window (calls made before 2026-12-24)
    gp_pct: Decimal = ZERO
    threshold: Decimal = ZERO


class ApprovalItem(BaseValueObject):
    """One row of an approval table. Money in VND per metre; None = not calculated yet."""

    id: str
    label: str
    sales: str = ""
    team: str = ""
    oc_nos: list[str] = Field(default_factory=list)
    names: list[str] = Field(default_factory=list)  # fabric code + name / item codes of the job order
    meters: Decimal | None = None
    rate: Decimal | None = None
    sell: Decimal | None = None
    cogs: Decimal | None = None
    gp: Decimal | None = None
    op: Decimal | None = None


class ApprovalFilter(BaseValueObject):
    """BR-218: empty cell = no filter."""

    sales: list[str] = Field(default_factory=list)
    teams: list[str] = Field(default_factory=list)
    oc_no: str = ""
    name: str = ""


class GroupAverage(BaseValueObject):
    """BR-219 averages of the ticked rows, USD per metre, weighted by metres."""

    count: int = 0
    meters: Decimal = ZERO
    sell: Decimal = ZERO
    cogs: Decimal = ZERO
    gp: Decimal = ZERO
    gp_pct: Decimal = ZERO
    op: Decimal = ZERO
    op_pct: Decimal = ZERO
    left_out: list[str] = Field(default_factory=list)
