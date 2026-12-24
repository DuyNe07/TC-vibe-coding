"""Filters used by several screens."""

import streamlit as st

from backend.features.so_tasks.dto.common_dto import FormOptionsDTO, TaskCategory
from frontend.core.base_page import BasePage
from frontend.features.so_tasks.components.display import ALL, member_labels


def category_filter(page: BasePage) -> TaskCategory | None:
    picked = st.segmented_control(
        "Phân loại",
        [ALL, *(c.value for c in TaskCategory)],
        default=ALL,
        required=True,
        key=page.key("category"),
        persist_state="session",
    )
    return None if picked in (None, ALL) else TaskCategory(picked)


def _member_name(page: BasePage) -> str:
    return f"member.{type(page).__name__}"


def chosen_member(page: BasePage) -> str | None:
    """Read before the backend call; the list of people only arrives with its answer (``member_filter``)."""
    return page.state.get(_member_name(page))


def member_filter(page: BasePage, options: FormOptionsDTO) -> None:
    labels = member_labels(options.members)
    ids = [None, *labels]
    chosen = chosen_member(page)
    if chosen not in ids:  # the person left the team meanwhile
        page.state.set(_member_name(page), None)
        st.rerun()
    key = page.key("member")
    st.selectbox(
        "Người làm",
        ids,
        index=ids.index(chosen),
        format_func=lambda member_id: labels.get(member_id, ALL),
        key=key,
        on_change=lambda: page.state.set(_member_name(page), st.session_state[key]),
    )
