"""Two people open the same form (rules 02, "Two people, one row"): who saves last is told, nothing is overwritten.
Each AppTest is one browser; the page is the smallest one that follows the rule."""

import pytest
from streamlit.testing.v1 import AppTest

from backend.core.base import ensure_unchanged, stamp_of
from backend.core.exceptions import StaleDataError
from frontend.features.so_tasks.components.edit_buffer import EditTable, rows_to_save


def _page() -> None:
    import streamlit as st

    from backend.core.base import BaseEntity, SqlRepository, ensure_unchanged, exclusive_on, stamp_of
    from backend.core.exceptions import AppError
    from frontend.core.session_state import SessionState

    class FormNote(BaseEntity):
        text: str = ""
        price: int = 0

    class FormNoteRepository(SqlRepository[FormNote]):
        table_name = "form_note"

    state, repository = SessionState("demo"), FormNoteRepository()
    note = repository.get("n1") or repository.add(FormNote(id="n1", text="first"))
    stamp = state.opened_with("text", stamp_of([note]))
    text = st.text_input("Text", note.text, key="text")
    if st.button("Save", key="save"):
        try:
            with exclusive_on(FormNoteRepository):
                stored = repository.get_or_raise("n1")
                ensure_unchanged(stamp, [stored])
                repository.update(stored.model_copy(update={"text": text}))
            state.forms_saved()
            st.rerun()
        except AppError as exc:
            st.error(exc.message)
    st.caption(repository.get_or_raise("n1").text)


def _open() -> AppTest:
    return AppTest.from_function(_page, default_timeout=30).run()


def _save(browser: AppTest, text: str) -> AppTest:
    browser.text_input(key="text").set_value(text)
    return browser.button(key="save").click().run()


def test_the_second_person_is_told_and_the_first_text_stays() -> None:
    first, second = _open(), _open()
    assert not _save(first, "from the first").error
    second.run()  # any click: the page reads the new data, the box keeps the old one
    refused = _save(second, "from the second")
    assert "vừa được người khác thay đổi" in refused.error[0].value
    assert refused.caption[0].value == "from the first"
    assert _save(refused, "again").error, "pressing twice must not get through"
    assert not _save(_open(), "after reloading").error


def test_the_same_person_saves_again_and_again() -> None:
    browser = _open()
    for text in ("one", "two", "three"):
        assert not _save(browser, text).error
        assert browser.caption[0].value == text


def test_saving_another_form_does_not_hide_a_change_of_somebody_else() -> None:
    def forms() -> None:
        import streamlit as st

        from frontend.core.session_state import SessionState

        state = SessionState("demo")
        for name in ("a", "b"):
            opened = state.opened_with(name, st.session_state.get(f"stored_{name}", "v1"))
            st.text_input(name, key=name)
            st.caption(opened)
        if st.button("Saved", key="saved"):
            state.forms_saved()

    page = AppTest.from_function(forms).run()
    page.session_state["stored_b"] = "v2"  # somebody else saved b
    page.run()
    page.button(key="saved").click().run()  # the user saves a: it gets a new version too
    page.session_state["stored_a"] = "v2"
    page.run()
    assert [c.value for c in page.caption] == ["v2", "v1"]  # a goes on, b is still refused


def test_stamp_of_nothing_is_not_an_empty_stamp() -> None:
    from backend.core.base import BaseEntity

    row = BaseEntity(id="x")
    assert stamp_of([]) == stamp_of([None]) != ""
    with pytest.raises(StaleDataError):
        ensure_unchanged(stamp_of([]), [row])  # nothing was stored when the form was opened, a row is there now
    ensure_unchanged("", [row])  # callers without a form
    ensure_unchanged(stamp_of([row]), [row.model_copy()])


def test_the_same_cell_changed_by_two_people() -> None:
    given = [{"id": "1", "Tên": "a", "Giờ": 1}]
    mine = [{"id": "1", "Tên": "b", "Giờ": 1}]
    other_cell = EditTable(given, now=[{"id": "1", "Tên": "a", "Giờ": 2}], shown=mine, dirty=True)
    assert rows_to_save(other_cell, keep_removed=True) == [{"id": "1", "Tên": "b", "Giờ": 2}]  # both are kept
    same_cell = EditTable(given, now=[{"id": "1", "Tên": "c", "Giờ": 1}], shown=mine, dirty=True)
    with pytest.raises(StaleDataError):
        rows_to_save(same_cell, keep_removed=True)
