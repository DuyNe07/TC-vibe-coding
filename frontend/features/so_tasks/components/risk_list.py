"""The block "Dự kiến trễ": tasks planned after their deadline (BR-51)."""

from collections.abc import Sequence

import streamlit as st

from backend.features.so_tasks.dto.common_dto import RiskDTO
from frontend.core.base_page import BasePage
from frontend.features.so_tasks.components.dialog_state import open_dialog
from frontend.features.so_tasks.components.display import datetime_text, day_month, md_escape

SHOWN = 10


def risk_list(page: BasePage, risks: Sequence[RiskDTO]) -> None:
    """Nothing is drawn without risks."""
    if not risks:
        return
    with st.container(border=True, gap="small"):
        st.markdown(f"**:red[Dự kiến trễ ({len(risks)})]**")
        for risk in risks[:SHOWN]:
            _risk(page, risk)
        rest = risks[SHOWN:]
        if rest:
            with st.expander(f"Xem thêm {len(rest)} việc"):
                for risk in rest:
                    _risk(page, risk)


def _risk(page: BasePage, risk: RiskDTO) -> None:
    left, right = st.columns([3, 2], gap="small", vertical_alignment="center")
    with left, st.container(gap="xxsmall"):
        st.button(
            md_escape(risk.title),
            type="tertiary",
            wrap=True,
            width="content",
            key=page.key(f"open.risk.{risk.task_id}"),
            on_click=open_dialog,
            args=(page, "detail"),
            kwargs={"task_id": risk.task_id},
        )
        st.caption(" · ".join(md_escape(part) for part in (risk.project_name, risk.people_names) if part))
    dates = f"Hạn {day_month(risk.due_date)}, dời sang :red[**{day_month(risk.new_date)}**]"
    who = f"{md_escape(risk.moved_by)}, {datetime_text(risk.moved_at)}" if risk.moved_at else ""
    lines = [dates, f":small[{who}]" if who else "", f":small[Lý do: {md_escape(risk.reason)}]" if risk.reason else ""]
    right.markdown("  \n".join(line for line in lines if line))
