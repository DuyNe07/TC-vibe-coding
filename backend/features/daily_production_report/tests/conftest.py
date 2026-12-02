"""Fixtures of the daily production report tests: fixed Vietnam clock, users with roles, valid numbers."""

from collections.abc import Callable, Iterator
from datetime import date, datetime
from decimal import Decimal
from io import BytesIO

import pytest
from openpyxl import Workbook

from backend.core.base import UploadedFileDTO
from backend.core.current_user import CurrentUser, set_current_user
from backend.features.daily_production_report.constants import VN_TZ

D = Decimal
KEY = "daily_production_report"

# Numbers that breach no threshold with the initial targets (4.4)
VALID_VALUES: dict[str, dict[str, Decimal]] = {
    "KNIT_HCM": {
        "inside_sale_kg": D(23722),
        "inside_processing_kg": D(376),
        "outside_kg": D(977),
        "single_running": D(84),
        "double_running": D(66),
        "yoko_running": D(62),
    },
    "KNIT_DN": {"output_m": D(4500), "machines_running": D(20)},
    "WEAVING": {
        "output_m": D("39425"),
        "a_grade_m": D("35185"),
        "loom_running": D(130),
        "twisting_running": D(35),
        "sizing_running": D(1),
    },
    "DYE_HCM": {
        "dyeing_kg": D(37500),
        "presetting_kg": D(30000),
        "finishing_kg": D(50000),
        "inbound_sales_kg": D(25000),
        "inbound_processing_kg": D(9000),
        "redye_pct": D("5.0"),
        "workshop_time_pct": D("91.7"),
    },
    "SEW": {
        "mo_full_day_usd": D("46.29"),
        "working_hours": D("8.79"),
        "target_mo_8h_usd": D("46.09"),
        "output_target_pcs": D(10000),
        "output_pcs": D(10670),
        "cutting_target_pcs": D(17000),
        "cutting_actual_pcs": D(11291),
        "matching_style_pct": D(83),
        "direct_sewers": D(317),
    },
    "SEW_XM1VL": {
        "old_mo_full_day_usd": D("36"),
        "new_mo_full_day_usd": D("25"),
        "old_working_hours": D("9"),
        "new_working_hours": D("9"),
        "target_mo_8h_usd": D("35"),
        "old_output_target_pcs": D(5000),
        "new_output_target_pcs": D(500),
        "old_output_pcs": D(5100),
        "new_output_pcs": D(520),
        "cutting_actual_pcs": D(6000),
        "old_matching_style_pct": D(90),
        "new_matching_style_pct": D(80),
        "old_direct_sewers": D(500),
        "new_direct_sewers": D(60),
    },
    "SPIN": {
        "spinning_closed": D(0),
        "mvs_closed": D(1),
        "spinning_output_kg": D("20202.6"),
        "mvs_output_kg": D("2894.6"),
        "inbound_kg": D("36752.6"),
    },
    "DYE_DN": {
        "dyeing_yds": D(60000),
        "inspection_yds": D(50000),
        "inbound_yds": D(50000),
        "redye_pct": D("8.52"),
        "defect_pct": D("0.9"),
    },
}


def valid_values(unit: str) -> dict[str, Decimal]:
    if unit in ("SEW_XM2", "SEW_XM3", "SEW_XM5"):
        return dict(VALID_VALUES["SEW"])
    if unit in ("SPIN_1", "SPIN_4"):
        values = dict(VALID_VALUES["SPIN"])
        if unit == "SPIN_1":
            values.update(spinning_output_kg=D(250), mvs_output_kg=D(11), inbound_kg=D("500"))
        return values
    return dict(VALID_VALUES[unit])


def vn(year: int, month: int, day: int, hour: int = 9, minute: int = 0) -> datetime:
    return datetime(year, month, day, hour, minute, tzinfo=VN_TZ)


def excel_file(sheets: dict[str, list[list[object]]], filename: str = "file.xlsx") -> UploadedFileDTO:
    workbook = Workbook()
    workbook.remove(workbook.active)
    for name, rows in sheets.items():
        sheet = workbook.create_sheet(name)
        for row in rows:
            sheet.append(row)
    buffer = BytesIO()
    workbook.save(buffer)
    return UploadedFileDTO(filename=filename, content=buffer.getvalue())


@pytest.fixture
def clock() -> Callable[[], datetime]:
    """Monday 30/11/2026 09:12 in Vietnam."""
    return lambda: vn(2026, 11, 30, 9, 12)


@pytest.fixture
def as_user() -> Iterator[Callable[..., CurrentUser]]:
    """Log a user in with roles of the app: ``as_user("thu.le", "SPIN_4")``; logged out after the test."""

    def login(username: str, *roles: str, is_admin: bool = False) -> CurrentUser:
        user = CurrentUser(
            username=username,
            is_admin=is_admin,
            permissions=frozenset({KEY, *(f"{KEY}/@{role}" for role in roles)}),
            admin_scoped=is_admin,
        )
        set_current_user(user)
        return user

    yield login
    set_current_user(None)


@pytest.fixture
def report_day() -> date:
    return date(2026, 11, 28)  # Saturday
