"""Tiles of day_calendar: colour, legend, and the word that stays readable without the colour."""

from datetime import date

from frontend.core.components.day_calendar import DayMark, _card, _legend, _tile

FULL = DayMark(day=date(2026, 12, 2), tone="good", status="Đủ công", start="07:32", end="17:29")


def test_a_plain_day_hides_its_word_but_keeps_it_for_screen_readers() -> None:
    assert "class='tc-day-quiet'>Đủ công" in _tile(FULL, False)
    for loud in (
        DayMark(day=FULL.day, tone="good", status="HR bổ sung"),
        DayMark(day=FULL.day, tone="short", status="Thiếu giờ", start="07:32", end="--:--"),
        DayMark(day=FULL.day, tone="missing", status="Thiếu vân tay", start="--:--", end="19:38"),
        DayMark(day=FULL.day, tone="leave", status="Nghỉ phép", start="07:31", end="12:00"),
    ):
        assert "tc-day-quiet" not in _tile(loud, False)


def test_the_month_is_written_once() -> None:
    assert "tc-day-month" not in _tile(FULL, False)
    assert "tc-day-month" in _tile(FULL, True), "first day shown"
    assert "tc-day-month" in _tile(DayMark(day=date(2026, 12, 1)), False)


def test_a_day_without_any_punch_shows_both_holes_in_the_week_only() -> None:
    nothing = DayMark(day=FULL.day, tone="missing", status="Thiếu vân tay", start="--:--", end="--:--")
    assert _card(nothing, False).count("--:--") == 2
    assert "--:--" not in _tile(nothing, False)
    assert "<dl>" not in _card(DayMark(day=FULL.day, tone="leave", status="Nghỉ phép"), False)


def test_legend_counts_each_status_in_colour_order() -> None:
    leave = DayMark(day=FULL.day, tone="leave", status="Thai sản <b>")
    text = _legend([leave, FULL, FULL, DayMark(day=FULL.day)])
    assert text.index("Đủ công <b>2</b>") < text.index("Thai sản &lt;b&gt; <b>1</b>")
    assert _legend([DayMark(day=FULL.day)]) == ""
