"""Constants of feature "Báo cáo sản xuất hằng ngày" (UPPER_CASE values only, no classes).

Catalogue of docs/business/daily_production_report.md: units (3), number cells (4.2a), fixed targets (4.4),
thresholds (4.6 / BR-31..BR-46), mail defaults (4.7), note templates (4.8), files (5.x).
"""

from datetime import date, timedelta, timezone
from decimal import Decimal
from typing import Final

from backend.features.daily_production_report.models.catalog import (
    DerivedRow,
    TargetItem,
    ThresholdDef,
    ThresholdMetric,
    UnitField,
    UnitInfo,
)
from backend.features.daily_production_report.models.enums import Comparison, UnitCode

FEATURE_KEY: Final = "daily_production_report"
VN_TZ: Final = timezone(timedelta(hours=7))  # app time = Vietnam time (section 7)
DEADLINE_HOUR: Final = 10  # BR-03
FIRST_DAY: Final = date(2026, 1, 1)  # BR-61, BR-74
APPROVER_ROLE: Final = "APPROVER"
D = Decimal

UNITS: Final = (
    UnitInfo(code=UnitCode.KNIT_HCM, name="Dệt kim HCM", mail_name="Knitting HCM", section=1, sheet_name="Det kim HCM"),
    UnitInfo(code=UnitCode.KNIT_DN, name="Dệt kim ĐN", mail_name="Knitting ĐN", section=1, sheet_name="Det kim DN"),
    UnitInfo(code=UnitCode.WEAVING, name="Dệt thoi", mail_name="Weaving HCM", section=2, sheet_name="Det thoi"),
    UnitInfo(code=UnitCode.DYE_HCM, name="Nhuộm HCM", mail_name="Dyeing", section=3, sheet_name="Nhuom HCM"),
    UnitInfo(code=UnitCode.SEW_XM2, name="May XM2", mail_name="XM2", section=4, sheet_name="May XM2"),
    UnitInfo(code=UnitCode.SEW_XM3, name="May XM3", mail_name="XM3", section=4, sheet_name="May XM3"),
    UnitInfo(code=UnitCode.SEW_XM5, name="May XM5", mail_name="XM5", section=4, sheet_name="May XM5"),
    UnitInfo(
        code=UnitCode.SEW_XM1VL, name="May XM1 Vĩnh Long", mail_name="XM1 (VL)", section=4, sheet_name="May XM1 VL"
    ),
    UnitInfo(code=UnitCode.SPIN_1, name="Sợi 1", mail_name="Spinning Mill 1", section=5, sheet_name="Soi 1"),
    UnitInfo(code=UnitCode.SPIN_4, name="Sợi 4", mail_name="Spinning Mill 4", section=5, sheet_name="Soi 4"),
    UnitInfo(code=UnitCode.DYE_DN, name="Nhuộm ĐN", mail_name="TCDN Dyeing", section=6, sheet_name="Nhuom DN"),
)
UNIT_BY_CODE: Final = {unit.code: unit for unit in UNITS}
SECTION_NAMES: Final = {1: "Knitting", 2: "Weaving", 3: "Dyeing", 4: "Sewing", 5: "Spinning", 6: "TCDN Dyeing"}
SEWING_UNITS: Final = (UnitCode.SEW_XM2, UnitCode.SEW_XM3, UnitCode.SEW_XM5, UnitCode.SEW_XM1VL)
SEWING_HCM_UNITS: Final = (UnitCode.SEW_XM2, UnitCode.SEW_XM3, UnitCode.SEW_XM5)
SPINNING_UNITS: Final = (UnitCode.SPIN_1, UnitCode.SPIN_4)
OLD_LINE, NEW_LINE, COMMON = "Chuyền cũ", "Chuyền mới", "Chung"

_SEWING_FIELDS: Final = (
    UnitField(field="mo_full_day_usd", label="MO cả ngày ($)", unit="$", decimals=2),
    UnitField(field="working_hours", label="Giờ làm", unit="giờ", decimals=2, positive=True, max_value=D(24)),
    UnitField(field="target_mo_8h_usd", label="Mục tiêu MO 8h ($)", unit="$", decimals=2, positive=True),
    UnitField(field="output_target_pcs", label="Mục tiêu sản lượng (pcs)", unit="pcs", positive=True),
    UnitField(field="output_pcs", label="Sản lượng (pcs)", unit="pcs"),
    UnitField(field="cutting_target_pcs", label="Mục tiêu cắt (pcs)", unit="pcs", required=False),
    UnitField(field="cutting_actual_pcs", label="Số cắt (pcs)", unit="pcs"),
    UnitField(field="matching_style_pct", label="% đồng bộ mã hàng", unit="%", decimals=1, is_percent=True),
    UnitField(field="direct_sewers", label="Số công nhân may", unit="người"),
)
_XM1VL_COMMON: Final = ("target_mo_8h_usd", "cutting_target_pcs", "cutting_actual_pcs")


def _xm1vl_fields() -> tuple[UnitField, ...]:
    fields: list[UnitField] = []
    for base in _SEWING_FIELDS:
        if base.field in _XM1VL_COMMON:
            fields.append(base.model_copy(update={"group": COMMON}))
            continue
        for prefix, group, suffix in (("old_", OLD_LINE, "chuyền cũ"), ("new_", NEW_LINE, "chuyền mới")):
            fields.append(
                base.model_copy(
                    update={"field": prefix + base.field, "label": f"{base.label} {suffix}", "group": group}
                )
            )
    order = [f.field for f in _SEWING_FIELDS]
    return tuple(
        sorted(fields, key=lambda f: (order.index(f.field.removeprefix("old_").removeprefix("new_")), f.group))
    )


_SPIN_FIELDS: Final = (
    UnitField(field="spinning_closed", label="Máy sợi con đóng", unit="máy", max_item="mc_spinning"),
    UnitField(field="mvs_closed", label="Máy MVS đóng", unit="máy", max_item="mc_mvs"),
    UnitField(field="spinning_output_kg", label="Sản lượng máy sợi con (kg)", unit="kg", decimals=1),
    UnitField(field="mvs_output_kg", label="Sản lượng máy MVS (kg)", unit="kg", decimals=1),
    UnitField(field="inbound_kg", label="Nhập kho (kg)", unit="kg", decimals=1, target_item="target_inbound_kg"),
)

UNIT_FIELDS: Final = {
    UnitCode.KNIT_HCM: (
        UnitField(
            field="inside_sale_kg", label="Inside - Sale order (kg)", unit="kg", target_item="target_inside_sale_kg"
        ),
        UnitField(
            field="inside_processing_kg",
            label="Inside - Processing order (kg)",
            unit="kg",
            target_item="target_inside_processing_kg",
        ),
        UnitField(field="outside_kg", label="Outside - Outsourcing (kg)", unit="kg", target_item="target_outside_kg"),
        UnitField(
            field="single_running", label="Máy Single chạy", unit="máy", target_item="mc_single", max_item="mc_single"
        ),
        UnitField(
            field="double_running", label="Máy Double chạy", unit="máy", target_item="mc_double", max_item="mc_double"
        ),
        UnitField(field="yoko_running", label="Máy Yoko chạy", unit="máy", target_item="mc_yoko", max_item="mc_yoko"),
    ),
    UnitCode.KNIT_DN: (
        UnitField(field="output_m", label="Sản lượng (mét)", unit="mét", target_item="target_output_m"),
        UnitField(
            field="machines_running",
            label="Máy Warp Knit + Circular Knit chạy",
            unit="máy",
            target_item="mc_total",
            max_item="mc_total",
        ),
    ),
    UnitCode.WEAVING: (
        UnitField(field="output_m", label="Sản lượng (mét)", unit="mét", decimals=1, target_item="target_output_m"),
        UnitField(field="a_grade_m", label="Hàng loại A (mét)", unit="mét", decimals=1),
        UnitField(
            field="loom_running", label="Máy dệt (Loom) chạy", unit="máy", target_item="mc_loom", max_item="mc_loom"
        ),
        UnitField(
            field="twisting_running",
            label="Máy se (Twisting) chạy",
            unit="máy",
            target_item="mc_twisting",
            max_item="mc_twisting",
        ),
        UnitField(
            field="sizing_running",
            label="Máy hồ (Sizing) chạy",
            unit="máy",
            target_item="mc_sizing",
            max_item="mc_sizing",
        ),
    ),
    UnitCode.DYE_HCM: (
        UnitField(field="dyeing_kg", label="Dyeing production (kg)", unit="kg"),
        UnitField(field="presetting_kg", label="Pre-setting Tenter (kg)", unit="kg"),
        UnitField(field="finishing_kg", label="Finish Tenter (kg)", unit="kg"),
        UnitField(field="inbound_sales_kg", label="Nhập kho - Sales order (kg)", unit="kg"),
        UnitField(field="inbound_processing_kg", label="Nhập kho - Processing order (kg)", unit="kg"),
        UnitField(field="redye_pct", label="Re-dye ratio (%)", unit="%", decimals=1, is_percent=True),
        UnitField(
            field="workshop_time_pct", label="Dyeing workshop (by time) (%)", unit="%", decimals=1, is_percent=True
        ),
    ),
    UnitCode.SEW_XM2: _SEWING_FIELDS,
    UnitCode.SEW_XM3: _SEWING_FIELDS,
    UnitCode.SEW_XM5: _SEWING_FIELDS,
    UnitCode.SEW_XM1VL: _xm1vl_fields(),
    UnitCode.SPIN_1: _SPIN_FIELDS,
    UnitCode.SPIN_4: _SPIN_FIELDS,
    UnitCode.DYE_DN: (
        UnitField(field="dyeing_yds", label="Dyeing output (yds)", unit="yds", target_item="cap_dyeing_yds"),
        UnitField(
            field="inspection_yds", label="Production inspection (yds)", unit="yds", target_item="cap_inspection_yds"
        ),
        UnitField(field="inbound_yds", label="Inbound warehouse (yds)", unit="yds", target_item="cap_inbound_yds"),
        UnitField(field="redye_pct", label="Re-dye (%)", unit="%", decimals=2, is_percent=True),
        UnitField(field="defect_pct", label="Defect (%)", unit="%", decimals=2, is_percent=True),
    ),
}

_T = TargetItem
TARGET_ITEMS: Final = (
    _T(
        unit_code=UnitCode.KNIT_HCM,
        item_code="target_inside_sale_kg",
        label="Mục tiêu Inside - Sale order (kg)",
        default=D(26500),
    ),
    _T(
        unit_code=UnitCode.KNIT_HCM,
        item_code="target_inside_processing_kg",
        label="Mục tiêu Inside - Processing order (kg)",
        default=D(2750),
    ),
    _T(
        unit_code=UnitCode.KNIT_HCM,
        item_code="target_outside_kg",
        label="Mục tiêu Outside - Outsourcing (kg)",
        default=D(3250),
    ),
    _T(unit_code=UnitCode.KNIT_HCM, item_code="mc_single", label="Tổng máy Single", default=D(103)),
    _T(unit_code=UnitCode.KNIT_HCM, item_code="mc_double", label="Tổng máy Double", default=D(86)),
    _T(unit_code=UnitCode.KNIT_HCM, item_code="mc_yoko", label="Tổng máy Yoko", default=D(85)),
    _T(unit_code=UnitCode.KNIT_DN, item_code="target_output_m", label="Mục tiêu sản lượng (mét)", default=D(4612)),
    _T(unit_code=UnitCode.KNIT_DN, item_code="mc_total", label="Tổng máy Warp Knit + Circular Knit", default=D(23)),
    _T(unit_code=UnitCode.WEAVING, item_code="target_output_m", label="Mục tiêu sản lượng (mét)", default=D(41500)),
    _T(unit_code=UnitCode.WEAVING, item_code="mc_loom", label="Tổng máy dệt", default=D(137)),
    _T(unit_code=UnitCode.WEAVING, item_code="mc_twisting", label="Tổng máy se", default=D(39)),
    _T(unit_code=UnitCode.WEAVING, item_code="mc_sizing", label="Tổng máy hồ", default=D(1)),
    _T(unit_code=UnitCode.SEW_XM1VL, item_code="old_lines", label="Số chuyền cũ", default=D(29)),
    _T(unit_code=UnitCode.SEW_XM1VL, item_code="new_lines", label="Số chuyền mới", default=D(3)),
    _T(unit_code=UnitCode.SPIN_1, item_code="mc_spinning", label="Tổng máy sợi con", default=D(4)),
    _T(unit_code=UnitCode.SPIN_1, item_code="mc_mvs", label="Tổng máy MVS", default=D(1)),
    _T(unit_code=UnitCode.SPIN_1, item_code="target_inbound_kg", label="Mục tiêu nhập kho (kg/ngày)", default=D(500)),
    _T(unit_code=UnitCode.SPIN_4, item_code="mc_spinning", label="Tổng máy sợi con", default=D(103)),
    _T(unit_code=UnitCode.SPIN_4, item_code="mc_mvs", label="Tổng máy MVS", default=D(4)),
    _T(unit_code=UnitCode.SPIN_4, item_code="target_inbound_kg", label="Mục tiêu nhập kho (kg/ngày)", default=D(21700)),
    _T(unit_code=UnitCode.DYE_DN, item_code="cap_dyeing_yds", label="Công suất nhuộm (yds)", default=D(74000)),
    _T(unit_code=UnitCode.DYE_DN, item_code="cap_inspection_yds", label="Công suất kiểm hàng (yds)", default=D(60000)),
    _T(unit_code=UnitCode.DYE_DN, item_code="cap_inbound_yds", label="Công suất nhập kho (yds)", default=D(60000)),
    _T(unit_code=UnitCode.DYE_DN, item_code="target_defect_pct", label="Mục tiêu % lỗi", default=D(1)),
)

_SEW_DERIVED: Final = (
    DerivedRow(
        label="MO 8h ($)", unit="$", actual_key="mo_8h", target_key="target__target_mo_8h_usd", percent_key="pct_mo"
    ),
)
_SPIN_DERIVED: Final = (
    DerivedRow(label="Máy sợi con chạy", unit="máy", actual_key="run_spinning", target_key="mc_spinning"),
    DerivedRow(label="Máy MVS chạy", unit="máy", actual_key="run_mvs", target_key="mc_mvs"),
)
DERIVED_ROWS: Final = {
    UnitCode.KNIT_HCM: (
        DerivedRow(
            label="Tổng sản lượng (kg)",
            unit="kg",
            actual_key="actual_total",
            target_key="target_total",
            percent_key="pct_total",
        ),
        DerivedRow(
            label="Tổng máy Knitting (Single + Double)",
            unit="máy",
            actual_key="run_knitting",
            target_key="mc_knitting",
            percent_key="pct_knitting",
        ),
    ),
    UnitCode.DYE_HCM: (
        DerivedRow(
            label="Tổng nhập kho (kg)",
            unit="kg",
            actual_key="inbound_total",
            target_key="target__inbound_sales_kg",
            percent_key="pct__inbound_sales_kg",
        ),
        DerivedRow(label="Tỷ lệ căng sấy (%)", unit="%", percent_key="tenter_ratio"),
    ),
    UnitCode.SEW_XM2: _SEW_DERIVED,
    UnitCode.SEW_XM3: _SEW_DERIVED,
    UnitCode.SEW_XM5: _SEW_DERIVED,
    UnitCode.SEW_XM1VL: (
        DerivedRow(
            label="MO 8h ($) chuyền cũ",
            group=OLD_LINE,
            unit="$",
            actual_key="old_mo_8h",
            target_key="target__target_mo_8h_usd",
            percent_key="old_pct_mo",
        ),
        DerivedRow(
            label="MO 8h ($) chuyền mới",
            group=NEW_LINE,
            unit="$",
            actual_key="new_mo_8h",
            target_key="target__target_mo_8h_usd",
            percent_key="new_pct_mo",
        ),
    ),
    UnitCode.SPIN_1: _SPIN_DERIVED,
    UnitCode.SPIN_4: _SPIN_DERIVED,
}


def _m(unit: UnitCode, metric: str, label: str) -> ThresholdMetric:
    return ThresholdMetric(unit_code=unit, metric=metric, label=label)


_B, _A, _M = Comparison.BELOW, Comparison.ABOVE, Comparison.MORE_THAN
THRESHOLDS: Final = (
    ThresholdDef(
        key="BR-31",
        rule_code="BR-31",
        unit_name="Dệt kim HCM",
        indicator="% sản lượng tổng",
        comparison=_B,
        default=D(70),
        metrics=(_m(UnitCode.KNIT_HCM, "pct_total", "% sản lượng tổng"),),
    ),
    ThresholdDef(
        key="BR-32",
        rule_code="BR-32",
        unit_name="Dệt kim ĐN",
        indicator="% sản lượng",
        comparison=_B,
        default=D(90),
        metrics=(_m(UnitCode.KNIT_DN, "pct__output_m", "% sản lượng"),),
    ),
    ThresholdDef(
        key="BR-33",
        rule_code="BR-33",
        unit_name="Dệt kim ĐN",
        indicator="Máy chạy",
        comparison=_B,
        default=D(5),
        value_unit="máy",
        decimals=0,
        metrics=(_m(UnitCode.KNIT_DN, "machines_running", "Máy chạy"),),
    ),
    ThresholdDef(
        key="BR-34",
        rule_code="BR-34",
        unit_name="Dệt thoi",
        indicator="% đạt",
        comparison=_B,
        default=D(80),
        metrics=(_m(UnitCode.WEAVING, "pct__output_m", "% đạt"),),
    ),
    ThresholdDef(
        key="BR-35",
        rule_code="BR-35",
        unit_name="Nhuộm HCM",
        indicator="% nhuộm",
        comparison=_B,
        default=D(90),
        metrics=(_m(UnitCode.DYE_HCM, "pct__dyeing_kg", "% nhuộm"),),
    ),
    ThresholdDef(
        key="BR-36",
        rule_code="BR-36",
        unit_name="Nhuộm HCM",
        indicator="% nhập kho",
        comparison=_B,
        default=D(90),
        metrics=(_m(UnitCode.DYE_HCM, "pct__inbound_sales_kg", "% nhập kho"),),
    ),
    ThresholdDef(
        key="BR-37",
        rule_code="BR-37",
        unit_name="Nhuộm HCM",
        indicator="% nhuộm lại",
        comparison=_A,
        default=D("8.5"),
        metrics=(_m(UnitCode.DYE_HCM, "redye_pct", "% nhuộm lại"),),
    ),
    ThresholdDef(
        key="BR-38",
        rule_code="BR-38",
        unit_name="Nhuộm HCM",
        indicator="Tỷ lệ căng sấy",
        comparison=_B,
        default=D(200),
        metrics=(_m(UnitCode.DYE_HCM, "tenter_ratio", "Tỷ lệ căng sấy"),),
    ),
    ThresholdDef(
        key="BR-39",
        rule_code="BR-39",
        unit_name="May (mọi xưởng)",
        indicator="Hiệu suất",
        comparison=_B,
        default=D(100),
        metrics=(
            *(_m(unit, "pct__output_pcs", "Hiệu suất") for unit in SEWING_HCM_UNITS),
            _m(UnitCode.SEW_XM1VL, "pct__old_output_pcs", "Hiệu suất chuyền cũ"),
            _m(UnitCode.SEW_XM1VL, "pct__new_output_pcs", "Hiệu suất chuyền mới"),
        ),
    ),
    ThresholdDef(
        key="BR-40",
        rule_code="BR-40",
        unit_name="May HCM (XM2, XM3, XM5)",
        indicator="MO 8h",
        comparison=_B,
        default=D(40),
        value_unit="$",
        decimals=2,
        metrics=tuple(_m(unit, "mo_8h", "MO 8h") for unit in SEWING_HCM_UNITS),
    ),
    ThresholdDef(
        key="BR-41",
        rule_code="BR-41",
        unit_name="May XM1 VL chuyền cũ",
        indicator="MO 8h",
        comparison=_B,
        default=D(32),
        value_unit="$",
        decimals=2,
        metrics=(_m(UnitCode.SEW_XM1VL, "old_mo_8h", "MO 8h chuyền cũ"),),
    ),
    ThresholdDef(
        key="BR-42",
        rule_code="BR-42",
        unit_name="May XM1 VL chuyền mới",
        indicator="MO 8h",
        comparison=_B,
        default=D(20),
        value_unit="$",
        decimals=2,
        metrics=(_m(UnitCode.SEW_XM1VL, "new_mo_8h", "MO 8h chuyền mới"),),
    ),
    ThresholdDef(
        key="BR-43",
        rule_code="BR-43",
        unit_name="May (mọi xưởng)",
        indicator="Giờ làm",
        comparison=_B,
        default=D("8.5"),
        value_unit="giờ",
        decimals=2,
        metrics=(
            *(_m(unit, "working_hours", "Giờ làm") for unit in SEWING_HCM_UNITS),
            _m(UnitCode.SEW_XM1VL, "old_working_hours", "Giờ làm chuyền cũ"),
            _m(UnitCode.SEW_XM1VL, "new_working_hours", "Giờ làm chuyền mới"),
        ),
    ),
    ThresholdDef(
        key="BR-44-SPIN_1",
        rule_code="BR-44",
        unit_name="Sợi 1",
        indicator="Máy sợi con đóng",
        comparison=_M,
        default=D(2),
        value_unit="máy",
        decimals=0,
        metrics=(_m(UnitCode.SPIN_1, "spinning_closed", "Máy sợi con đóng"),),
    ),
    ThresholdDef(
        key="BR-44-SPIN_4",
        rule_code="BR-44",
        unit_name="Sợi 4",
        indicator="Máy sợi con đóng",
        comparison=_M,
        default=D(3),
        value_unit="máy",
        decimals=0,
        metrics=(_m(UnitCode.SPIN_4, "spinning_closed", "Máy sợi con đóng"),),
    ),
    ThresholdDef(
        key="BR-45",
        rule_code="BR-45",
        unit_name="Sợi 4",
        indicator="% đạt nhập kho",
        comparison=_B,
        default=D(90),
        metrics=(_m(UnitCode.SPIN_4, "pct__inbound_kg", "% đạt nhập kho"),),
    ),
    ThresholdDef(
        key="BR-46-DYEING",
        rule_code="BR-46",
        unit_name="Nhuộm ĐN",
        indicator="% nhuộm",
        comparison=_B,
        default=D(30),
        metrics=(_m(UnitCode.DYE_DN, "pct__dyeing_yds", "% nhuộm"),),
    ),
    ThresholdDef(
        key="BR-46-REDYE",
        rule_code="BR-46",
        unit_name="Nhuộm ĐN",
        indicator="% nhuộm lại",
        comparison=_A,
        default=D(10),
        decimals=2,
        metrics=(_m(UnitCode.DYE_DN, "redye_pct", "% nhuộm lại"),),
    ),
)
THRESHOLD_BY_KEY: Final = {item.key: item for item in THRESHOLDS}
MAX_PERCENT_THRESHOLD: Final = D(1000)  # BR-63

DEFAULT_MAIL_GREETING: Final = "Dear Mr. Song,\n         Mr. Brian,\n(for report)"
DEFAULT_MAIL_INTRO: Final = "I would like to send you the daily report of production on {date}."
DEFAULT_MAIL_CLOSING: Final = "Thank You & Best Regards!"
DEFAULT_MAIL_SIGNATURE: Final = (
    "NGUYEN HOANG ANH THY (Ms.)\nProductivity Innovation (PI) Team - ESI\nMobile: 0938 452 732"
)
MAIL_DATE_PLACEHOLDER: Final = "{date}"
MAIL_LIMITS: Final = {"greeting": 500, "intro_template": 300, "closing": 200, "signature": 500}  # 4.7
DEFAULT_NOTE_TEMPLATES: Final = (
    "Output was low due to machine breakdown.",
    "Output was low due to shortage of raw material.",
    "Output was low due to order change.",
    "Output was low due to power cut.",
    "Output was low due to lack of workers.",
)

MAX_NOTE_LENGTH: Final = 1000
MAX_REASON_LENGTH: Final = 500
MAX_SECTION_NOTE_LENGTH: Final = 3000
MAX_TEMPLATE_LENGTH: Final = 300
REPORT_DAYS_LIMIT: Final = 30

# Files (section 5, BR-70)
ALLOWED_EXTENSIONS: Final = (".xlsx", ".xls")
MAX_FILE_MB: Final = 10
MAX_HISTORY_ROWS: Final = 400
READ_ROW_CAP: Final = 5000  # rows read from one sheet before BR-70 is checked
SEWING_SHEET: Final = "May"
SEWING_UNIT_COLUMN: Final = "Xưởng"
SEWING_LINE_COLUMN: Final = "Nhóm chuyền"
SEWING_ALL_LINES: Final = "Tất cả"
SEWING_COLUMNS: Final = (
    "Xưởng",
    "Nhóm chuyền",
    "MO cả ngày ($)",
    "Giờ làm",
    "Mục tiêu MO 8h ($)",
    "Mục tiêu sản lượng (pcs)",
    "Sản lượng (pcs)",
    "Mục tiêu cắt (pcs)",
    "Số cắt (pcs)",
    "% đồng bộ mã hàng",
    "Số công nhân may",
)
SEWING_FILE_UNIT_NAMES: Final = {
    UnitCode.SEW_XM2: "XM2",
    UnitCode.SEW_XM3: "XM3",
    UnitCode.SEW_XM5: "XM5",
    UnitCode.SEW_XM1VL: "XM1 VL",
}
SEWING_TEMPLATE_NAME: Final = "mau-so-may-{unit}.xlsx"
HISTORY_TEMPLATE_NAME: Final = "mau-lich-su-bao-cao-san-xuat.xlsx"
HISTORY_DATE_COLUMN: Final = "Ngày"
HISTORY_NOTE_COLUMN: Final = "Ghi chú"
REPORT_FILE_NAME: Final = "bao-cao-san-xuat-{date}.xlsx"
REPORT_SHEET: Final = "Report"
KNITTING_MONTHS: Final = (
    "JANUARY", "FEBRUARY", "MARCH", "APRIL", "MAY", "JUNE",
    "JULY", "AUGUST", "SEPTEMBER", "OCTOBER", "NOVEMBER", "DECEMBER",
)  # fmt: skip
DYEING_SHEET: Final = "Daily report"
SPINNING_SHEET: Final = "bao cao sl ngay"
