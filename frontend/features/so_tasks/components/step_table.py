"""The table where steps are typed in one go: name, day, start, duration (BR-42, BR-46, BR-50)."""

from collections.abc import Sequence
from typing import Any

import streamlit as st

from backend.features.so_tasks.dto.common_dto import parse_day
from backend.features.so_tasks.dto.task_dto import StepDTO, StepInputDTO
from frontend.core.components import editable_table
from frontend.features.so_tasks.components.display import (
    CLOCK_CHOICES,
    EMPTY,
    cell_clock,
    cell_hours,
    clock_cell,
    date_text,
    duration_choices,
    hours_cell,
    today_vn,
)

BLANK_ROWS = 3  # to start with: an empty table does not show where to type
TITLE, DAY, START, LENGTH = "Tên bước", "Ngày làm", "Giờ bắt đầu", "Thời lượng"


def time_columns(hours: Sequence[float | None]) -> dict[str, Any]:
    """Start and duration as lists to choose from; ``hours`` = the stored ones, which may be no usual choice."""
    return {
        START: st.column_config.SelectboxColumn(options=CLOCK_CHOICES, default=EMPTY),
        LENGTH: st.column_config.SelectboxColumn(options=duration_choices(hours), default=EMPTY),
    }


def step_table(steps: Sequence[StepDTO], *, key: str) -> list[dict[str, Any]]:
    """The rows as typed; new rows at the end have no ``id``. An empty day is a blank cell, never "None"."""
    rows = editable_table(
        [
            {
                "id": s.id,
                TITLE: s.title,
                DAY: date_text(s.planned_date) if s.planned_date else "",
                START: clock_cell(s.start_time, EMPTY),
                LENGTH: hours_cell(s.estimated_hours),
            }
            for s in steps
        ]
        or [{"id": None, TITLE: "", DAY: "", START: EMPTY, LENGTH: EMPTY} for _ in range(BLANK_ROWS)],
        key=key,
        columns=["id", TITLE, DAY, START, LENGTH],
        column_order=[TITLE, DAY, START, LENGTH],
        column_config={
            TITLE: st.column_config.TextColumn(width="medium", max_chars=200, default=""),
            DAY: st.column_config.TextColumn(default="", help="Ngày/tháng/năm, ví dụ 5/1"),
            **time_columns([s.estimated_hours for s in steps]),
        },
        allow_add_delete=True,
    )
    return [row for row in rows if row.get("id") or has_text(row)]


def has_text(row: dict[str, Any]) -> bool:
    return any(value not in (None, "", EMPTY) for value in row.values())


def typed_steps(rows: Sequence[dict[str, Any]], stored: Sequence[StepDTO] = ()) -> tuple[list[StepInputDTO], str]:
    """(only the new and changed steps, what is wrong with a typed day)."""
    known = {s.id: s for s in stored}
    found = []
    for row in rows:
        try:
            day = parse_day(row[DAY], today_vn()) if (row[DAY] or "").strip() else None
        except ValueError:
            return [], f'Ngày "{row[DAY]}" không đúng. Hãy nhập theo ngày/tháng/năm.'
        old = known.get(row.get("id"))
        cells = {
            "title": row[TITLE] or "",
            "planned_date": day,
            "start_time": cell_clock(row[START]),
            "estimated_hours": cell_hours(row[LENGTH], old.estimated_hours if old else None),
        }
        if old is None:
            found.append(StepInputDTO(**cells))
        elif (edit := step_input(old, **cells)) != step_input(old):
            found.append(edit)
    return found, ""


def step_input(step: StepDTO, **changes: Any) -> StepInputDTO:
    """A step as it is stored, with ``changes``."""
    names = ("id", "title", "assignee_id", "due_date", "planned_date", "start_time", "estimated_hours")
    return StepInputDTO(**({name: getattr(step, name) for name in names} | changes))
