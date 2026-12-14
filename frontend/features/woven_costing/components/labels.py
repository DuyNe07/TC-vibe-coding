"""Display helpers: status badges, rate <-> percent (display unit only), Vietnamese numbers."""

from collections.abc import Iterable
from decimal import Decimal, InvalidOperation
from typing import Any

from backend.features.woven_costing.dto.common_dto import CostsheetStatus
from frontend.features.woven_costing.components.i18n import format_number, st

HUNDRED = Decimal(100)
STATUS_STYLE: dict[str, tuple[str, str]] = {
    CostsheetStatus.NHAP.value: ("gray", ":material/edit_note:"),
    CostsheetStatus.CHO_DUYET.value: ("orange", ":material/hourglass_top:"),
    CostsheetStatus.TRA_LAI.value: ("red", ":material/undo:"),
    CostsheetStatus.DA_DUYET.value: ("green", ":material/check:"),
    CostsheetStatus.DA_CHOT_DON.value: ("blue", ":material/verified:"),
    CostsheetStatus.HUY.value: ("gray", ":material/block:"),
    CostsheetStatus.DA_THAY_THE.value: ("violet", ":material/history:"),
}
STATUS_OPTIONS = [s.value for s in CostsheetStatus]
FLAG = "🟠"
RED_FLAG = "🔴"


def status_badge(status: Any) -> None:
    label = text(status)
    color, icon = STATUS_STYLE.get(label, ("gray", ":material/info:"))
    st.badge(label, color=color, icon=icon)  # type: ignore[arg-type]


def status_column(label: str = "Trạng thái") -> Any:
    """Coloured status tag inside read-only tables (cell value = list with one status)."""
    return st.column_config.MultiselectColumn(
        label, options=STATUS_OPTIONS, color=[STATUS_STYLE[s][0] for s in STATUS_OPTIONS]
    )


def dec(value: Any) -> Decimal | None:
    """Cell / widget value -> Decimal (None stays None)."""
    if value is None or value == "":
        return None
    try:
        return Decimal(str(value))
    except (InvalidOperation, ValueError):
        return None


def num(value: Any) -> float | None:
    """Decimal -> float for tables and number inputs."""
    return None if value is None else float(value)


def to_pct(value: Any) -> float | None:
    """Rate 0..1 -> percent shown on screen (x100)."""
    rate = dec(value)
    return None if rate is None else float(rate * HUNDRED)


def from_pct(value: Any) -> Decimal | None:
    """Percent typed on screen -> rate 0..1 sent to the backend."""
    percent = dec(value)
    return None if percent is None else percent / HUNDRED


def pct_text(value: Any, decimals: int = 2) -> str:
    rate = dec(value)
    return "-" if rate is None else f"{format_number(rate * HUNDRED, decimals)}%"


def enum_values(enum_cls: Iterable[Any]) -> list[str]:
    return [member.value for member in enum_cls]


def text(value: Any) -> str:
    """Enum / None -> plain text for tables and widgets."""
    if value is None:
        return ""
    return str(getattr(value, "value", value))


def index_of(options: list[Any], value: Any) -> int | None:
    """Position of value in options (None when absent): default of a selectbox."""
    try:
        return options.index(value)
    except ValueError:
        return None


def with_value(options: Iterable[str], value: str | None) -> list[str]:
    """Options plus the stored value when it is no longer in the list (old data stays visible)."""
    result = list(dict.fromkeys(o for o in options if o))
    if value and value not in result:
        result.insert(0, value)
    return result


def text_or_empty(value: Any) -> str:
    return "" if value is None else str(value).strip()


# ---- BR-174 (2026-12-09): mandatory cells -----------------------------------------------------------------------------
STAR = ":red[\\*]"  # a red * (escaped so it is not read as italics)
REQUIRED_NOTE = f"Ô có dấu {STAR} là bắt buộc."
MISSING_KEY = "wc.missing_fields"  # names of the cells left empty at the last Lưu / Tạo / Gửi (page state)


def req(label: str, required: bool = True) -> str:
    """Label of a mandatory cell: a red * after the name (only when the cell is mandatory in this case)."""
    return f"{label} {STAR}" if required else label


def req_column(label: str) -> str:
    """Column title of a mandatory table column: the title cannot be coloured, so a plain * is added."""
    return f"{label} *"


def required_note() -> None:
    st.caption(REQUIRED_NOTE)


def missing_names(cells: dict[str, Any]) -> list[str]:
    """Names of the mandatory cells that are empty (None, "", 0 for amounts)."""
    return [name for name, value in cells.items() if value in (None, "") or (isinstance(value, (int, float, Decimal))
                                                                             and not isinstance(value, bool)
                                                                             and value <= 0)]  # fmt: skip


MISSING_OWNER = "wc.missing_owner"  # the form the names belong to ("new" or the costsheet id)


def mark_missing(state: Any, names: list[str], owner: str = "") -> None:
    state.set(MISSING_KEY, list(names))
    if owner:
        state.set(MISSING_OWNER, owner)


def reset_missing(state: Any, owner: str) -> None:
    """Forget the empty cells marked on another form (create panel / another costsheet)."""
    if state.get(MISSING_OWNER) != owner:
        state.set(MISSING_KEY, [])
        state.set(MISSING_OWNER, owner)


def missing_hint(state: Any, name: str) -> None:
    """Red "Chưa nhập" under a single cell left empty at the last Lưu / Tạo / Gửi."""
    if name in (state.get(MISSING_KEY) or []):
        st.caption(":red[Chưa nhập]")


def missing_banner(names: list[str]) -> None:
    st.error(f"Chưa nhập đủ: {', '.join(names)}.", icon=":material/error:")


TEAM_NAMES = {"DET": "Dệt"}  # BR-188 (2026-12-14): the team Dệt is stored "DET"


def team_text(value: Any) -> str:
    """Team of a document as shown on screen ("DET" -> "Dệt"; FS1 / FS2 / SO unchanged)."""
    raw = text(value)
    return TEAM_NAMES.get(raw, raw)
