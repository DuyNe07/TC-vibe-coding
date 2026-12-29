"""DragBoard and align_text: they render, and a drop sent by the browser counts only when the board allows it."""

import pytest
from streamlit.testing.v1 import AppTest

from frontend.core.components import DragBoard, Drop, align_text


def _page() -> None:
    import streamlit as st

    from frontend.core.components import DragBoard, align_text

    board = DragBoard("demo::Page.plan")
    for column, day in zip(st.columns(2), ("mon", "tue"), strict=True):
        with column, board.zone(day):
            if day == "mon":
                with board.card("a", border=True), align_text("left", key="names"):
                    st.button("Việc a")
    st.text(f"drop={board.dropped()}")


def _board(*, sortable: bool = False) -> DragBoard:
    board = DragBoard("k", sortable=sortable)
    board._zones = {"mon": "an", "tue": "an", "other": "binh"}
    board._cards = {"a": "mon", "b": "mon", "c": "tue"}
    return board


def test_a_board_renders_and_reports_nothing_before_a_drop() -> None:
    app = AppTest.from_function(_page, default_timeout=60).run()
    assert not app.exception, [e.value for e in app.exception]
    assert app.text[0].value == "drop=None"
    assert app.button[0].label == "Việc a"


def test_a_drop_on_another_zone_is_reported() -> None:
    assert _board()._checked({"card": "a", "zone": "tue", "before": None}) == Drop(card="a", source="mon", zone="tue")


@pytest.mark.parametrize(
    "sent",
    [
        None,
        "a",
        {},
        {"card": "locked", "zone": "tue"},  # not on the board, or a locked card
        {"card": "a", "zone": "nowhere"},
        {"card": "a", "zone": "other"},  # another group
        {"card": "a", "zone": "mon"},  # the zone it is in
    ],
)
def test_an_impossible_drop_is_ignored(sent: object) -> None:
    assert _board()._checked(sent) is None


def test_a_sortable_board_tells_the_card_it_was_dropped_on() -> None:
    board = _board(sortable=True)
    assert board._checked({"card": "a", "zone": "mon", "before": "b"}) == Drop("a", "mon", "mon", "b")
    assert board._checked({"card": "a", "zone": "tue", "before": "b"}) == Drop("a", "mon", "tue", None)


def test_wrong_use_is_refused() -> None:
    with pytest.raises(ValueError, match="inside"), DragBoard("k").card("a"):
        pass
    with pytest.raises(ValueError, match="align"):
        align_text("middle", key="x")  # type: ignore[arg-type]
