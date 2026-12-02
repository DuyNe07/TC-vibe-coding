"""Vietnamese labels used by the pages of this feature."""

UNIT_NAMES: dict[str, str] = {
    "KNIT_HCM": "Dệt kim HCM",
    "KNIT_DN": "Dệt kim ĐN",
    "WEAVING": "Dệt thoi",
    "DYE_HCM": "Nhuộm HCM",
    "SEW_XM2": "May XM2",
    "SEW_XM3": "May XM3",
    "SEW_XM5": "May XM5",
    "SEW_XM1VL": "May XM1 Vĩnh Long",
    "SPIN_1": "Sợi 1",
    "SPIN_4": "Sợi 4",
    "DYE_DN": "Nhuộm ĐN",
}
ALL_UNITS = "ALL"  # note templates for every unit
ALL_UNITS_LABEL = "Tất cả"
UNIT_COUNT = len(UNIT_NAMES)

STATUS_RECEIVING = "Đang nhận số"
STATUS_APPROVED = "Đã duyệt"
STATUS_HISTORY = "Lịch sử"
RETURNABLE = ("Đã gửi", "Gửi trễ", "Không sản xuất")
NO_PRODUCTION = "Không sản xuất"


def unit_name(code: str | None) -> str:
    if not code or code == ALL_UNITS:
        return ALL_UNITS_LABEL
    return UNIT_NAMES.get(code, code)


def day_text(value: object) -> str:
    """date -> dd/mm/yyyy ("" when missing)."""
    return value.strftime("%d/%m/%Y") if hasattr(value, "strftime") else ""
