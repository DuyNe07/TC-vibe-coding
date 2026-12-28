"""UC-102 / BR-177..BR-178 the screens of the app in the viewer's language.

Pages and components of the app use ``st`` and the shared components FROM THIS MODULE instead of ``streamlit`` /
``frontend.core.components``: every text they show goes through ``tr`` (labels, titles, help, messages, option names,
table headers and list values), numbers are written the English way (BR-178). Values the page gets back (selected
option, edited rows, ticked rows) stay exactly what the page gave: only what is SHOWN changes. Tiếng Việt (default):
everything is passed through untouched.
"""

from collections.abc import Callable, Iterable, Mapping
from functools import wraps
from typing import Any

import pandas as pd
import streamlit as _st
from streamlit.delta_generator import DeltaGenerator
from streamlit.runtime.scriptrunner import get_script_run_ctx

from backend.core.base import EmptyRequest
from backend.core.exceptions import AppError, BusinessRuleViolation
from backend.core.gateway import gateway
from backend.features.woven_costing import WovenCostingController
from backend.features.woven_costing.dto.language_dto import AppLanguage
from frontend.core import components as _core
from frontend.core import formatting as _fmt
from frontend.features.woven_costing.components.i18n_text import DONE, Translator, build_catalog, done_number

LANGUAGE_KEY = "woven_costing.language"
_translator: Translator | None = None


# ---- language
def language() -> AppLanguage:
    if get_script_run_ctx(suppress_warning=True) is None:
        return AppLanguage.VI
    return AppLanguage(_st.session_state.get(LANGUAGE_KEY, AppLanguage.VI.value))


def is_english() -> bool:
    return language() == AppLanguage.EN


def set_language(value: AppLanguage | str) -> None:
    _st.session_state[LANGUAGE_KEY] = AppLanguage(value).value


def _get_translator() -> Translator:
    global _translator
    if _translator is None:  # the dictionary never changes while the app runs
        texts = gateway.open(WovenCostingController).get_translations(EmptyRequest()).texts
        _translator = Translator(build_catalog(texts))
    return _translator


def tr(text: Any) -> Any:
    """The text in the viewer's language (BR-177); anything that is not a text is returned as it is."""
    if not isinstance(text, str) or not text or not is_english():
        return text
    return _get_translator().english(text)


def _drawn(text: Any) -> Any:
    """``tr`` for a text given to the screen now: without the marks of ``format_number``."""
    shown = tr(text)
    return shown.replace(DONE, "") if isinstance(shown, str) else shown


def bilingual(title: str, english: bool | None = None) -> str:
    """BR-181 "Việc chờ tôi · My tasks" -> the part of the viewer's language."""
    vi, _, en = title.partition(" · ")
    return (en or vi) if (is_english() if english is None else english) else vi


def tr_error(exc: AppError) -> AppError:
    """The same error with its message in the viewer's language (each broken rule on its own)."""
    if not is_english():
        return exc
    if isinstance(exc, BusinessRuleViolation) and exc.violations:
        parts = [tr(getattr(v, "message", str(v))) for v in exc.violations]
        message = "; ".join(parts)
    else:
        message = tr(exc.message)
    exc.message = message
    exc.args = (message,)
    return exc


# ---- numbers (BR-178) -----------------------------------------------------------------------------------------------
def format_number(value: Any, decimals: int = 0) -> str:
    text = _fmt.format_number(value, decimals)
    return done_number(text) if is_english() and value is not None else text


def format_currency(value: Any, suffix: str = " ₫") -> str:
    return "-" if value is None else f"{format_number(value)}{suffix}"


format_datetime = _fmt.format_datetime

ENGLISH_FORMATS = {"localized": "%,.2f", "%.0f": "%,.0f", "%.2f": "%,.2f", "%d": "%,d", "%.2f %%": "%,.2f %%"}


def _number_format(fmt: Any) -> Any:
    return ENGLISH_FORMATS.get(fmt, fmt) if is_english() and isinstance(fmt, str) else fmt


# ---- streamlit with translated texts --------------------------------------------------------------------------------
# function -> (positions of text arguments, names of text keyword arguments)
_TEXT_ARGS: dict[str, tuple[tuple[int, ...], tuple[str, ...]]] = {
    **{
        name: ((0,), ("body", "help"))
        for name in (
            "markdown",
            "caption",
            "title",
            "header",
            "subheader",
            "text",
            "info",
            "warning",
            "error",
            "success",
            "toast",
            "exception",
        )
    },
    **{
        name: ((0,), ("label", "help", "placeholder"))
        for name in (
            "button",
            "download_button",
            "form_submit_button",
            "checkbox",
            "toggle",
            "text_input",
            "text_area",
            "number_input",
            "date_input",
            "time_input",
            "file_uploader",
            "color_picker",
            "slider",
            "link_button",
            "popover",
            "expander",
            "status",
            "page_link",
            "camera_input",
            "chat_input",
            "feedback",
        )
    },
    **{
        name: ((0,), ("label", "help", "placeholder"))
        for name in ("selectbox", "radio", "multiselect", "segmented_control", "pills", "select_slider", "menu_button")
    },
    "badge": ((0,), ("label",)),
    "spinner": ((0,), ("text",)),
    "progress": ((1,), ("text",)),
    "metric": ((0,), ("label", "help")),
    "dialog": ((0,), ("title",)),
}
_OPTION_WIDGETS = {"selectbox", "radio", "multiselect", "segmented_control", "pills", "select_slider", "menu_button"}


def _translated_call(name: str, function: Callable[..., Any]) -> Callable[..., Any]:
    positions, keywords = _TEXT_ARGS[name]

    @wraps(function)
    def call(*args: Any, **kwargs: Any) -> Any:
        if not is_english():
            return function(*args, **kwargs)
        args = tuple(_drawn(a) if i in positions else a for i, a in enumerate(args))
        for word in keywords:
            if word in kwargs:
                kwargs[word] = _drawn(kwargs[word])
        if name == "multiselect" and kwargs.get("key"):  # it keeps the shown names: one box per language
            kwargs["key"] = f"{kwargs['key']}.en"
        if name in _OPTION_WIDGETS:
            shown = kwargs.get("format_func")
            kwargs["format_func"] = (lambda v, f=shown: _drawn(f(v))) if shown else (lambda v: _drawn(str(v)))
            if "captions" in kwargs and kwargs["captions"]:
                kwargs["captions"] = [_drawn(c) for c in kwargs["captions"]]
        if name == "metric":
            args = tuple(_drawn(a) if i == 1 and isinstance(a, str) else a for i, a in enumerate(args))
            for word in ("value", "delta"):
                if isinstance(kwargs.get(word), str):
                    kwargs[word] = _drawn(kwargs[word])
        return function(*args, **kwargs)

    return call


class _ColumnConfig:
    """``st.column_config`` with translated labels / help / options shown, English number formats."""

    def __getattr__(self, name: str) -> Any:
        function = getattr(_st.column_config, name)

        @wraps(function)
        def call(*args: Any, **kwargs: Any) -> Any:
            if not is_english():
                return function(*args, **kwargs)
            args = tuple(tr(a) if i == 0 else a for i, a in enumerate(args))
            for word in ("label", "help"):
                if word in kwargs:
                    kwargs[word] = tr(kwargs[word])
            if name == "NumberColumn":
                kwargs["format"] = _number_format(kwargs.get("format", "localized"))
            return function(*args, **kwargs)

        return call


_COLUMN_CONFIG = _ColumnConfig()


def _area(value: Any) -> Any:
    """Columns, tabs, containers, forms... the page draws into keep translating what is drawn in them."""
    if isinstance(value, DeltaGenerator):
        return _Area(value)
    if isinstance(value, (list, tuple)) and value and all(isinstance(v, DeltaGenerator) for v in value):
        return [_Area(v) for v in value]
    return value


class _Area:
    """``streamlit`` (or one part of the page) whose texts are shown in the viewer's language."""

    def __init__(self, target: Any) -> None:
        object.__setattr__(self, "_target", target)

    def __getattr__(self, name: str) -> Any:
        if name == "column_config":
            return _COLUMN_CONFIG
        attribute = getattr(self._target, name)
        if name == "sidebar" or isinstance(attribute, DeltaGenerator):
            return _area(attribute)
        if not callable(attribute) or isinstance(attribute, type):
            return attribute
        if name == "write":
            return lambda *a, **k: _area(attribute(*(_drawn(x) for x in a), **k))
        if name == "tabs":
            return lambda tabs, *a, **k: _area(attribute([_drawn(t) for t in tabs], *a, **k))
        function = _translated_call(name, attribute) if name in _TEXT_ARGS else attribute
        return wraps(attribute)(lambda *a, **k: _area(function(*a, **k)))

    def __enter__(self) -> "_Area":
        self._target.__enter__()
        return self

    def __exit__(self, *exc: Any) -> Any:
        return self._target.__exit__(*exc)


st: Any = _Area(_st)


# ---- shared components with translated texts ------------------------------------------------------------------------
def panel(title: str | None = None, *, icon: str = "", description: str = "", key: str | None = None) -> Any:
    return _core.panel(_drawn(title), icon=icon, description=_drawn(description), key=key)


TILE_LABELS = {"Số phiếu": "Documents"}  # on a tile it counts documents; as a column / label it is "Document no."


def _tile_label(label: Any) -> Any:
    return TILE_LABELS[label] if is_english() and label in TILE_LABELS else _drawn(label)


def stat_row(items: Iterable[tuple[Any, ...]]) -> None:
    _core.stat_row([(_tile_label(i[0]), _shown_value(i[1]), *(_drawn(x) for x in i[2:])) for i in items])


def empty_state(message: str, hint: str = "", icon: str = "📭") -> None:
    _core.empty_state(_drawn(message), _drawn(hint), icon)


def section_title(text: str, icon: str = "") -> None:
    _core.section_title(_drawn(text), icon)


def show_success(message: str) -> None:
    _core.show_success(_drawn(message))


def show_error(exc: AppError) -> None:
    _core.show_error(tr_error(exc))


def download_button(source: Any, *, label: str, key: str, primary: bool = False, file_name: str | None = None) -> None:
    _core.download_button(source, label=tr(label), key=key, primary=primary, file_name=file_name)


def file_upload(label: str, *, types: Any, key: str, help: str | None = None) -> Any:
    return _core.file_upload(tr(label), types=types, key=key, help=tr(help))


def _shown_value(value: Any) -> Any:
    return _drawn(value) if isinstance(value, str) else value


def _labels(columns: Iterable[str], config: Mapping[str, Any] | None, *, options: bool = False) -> dict[str, Any]:
    """Every column gets its header in the viewer's language (the data keeps its own column names). Settings made
    before the language was known (kept in the page) are translated too; ``options`` (read-only tables only) also
    turns the list values of a tag / list column into the viewer's language."""
    result = {k: _english_setting(v, options) if isinstance(v, dict) else v for k, v in dict(config or {}).items()}
    for column in columns:
        current = result.get(column, "missing")
        if current == "missing":
            result[column] = {"label": tr(column)}
        elif isinstance(current, str):
            result[column] = tr(current)
        elif isinstance(current, dict) and not current.get("label"):
            result[column] = {**current, "label": tr(column)}
    return result


def _english_setting(setting: dict[str, Any], options: bool) -> dict[str, Any]:
    done = {**setting}
    for word in ("label", "help"):
        if isinstance(done.get(word), str):
            done[word] = tr(done[word])
    kind = done.get("type_config")
    if isinstance(kind, dict):
        kind = {**kind}
        if isinstance(kind.get("format"), str):
            kind["format"] = _number_format(kind["format"])
        if options and isinstance(kind.get("options"), list):
            kind["options"] = [
                {**o, "value": tr(o["value"])} if isinstance(o, dict) and isinstance(o.get("value"), str)
                else tr(o) if isinstance(o, str) else o
                for o in kind["options"]
            ]  # fmt: skip
        done["type_config"] = kind
    return done


def _cell(value: Any) -> Any:
    if isinstance(value, str):
        return _drawn(value)
    if isinstance(value, list):  # tag columns: ["Đã duyệt"]
        return [_drawn(v) if isinstance(v, str) else v for v in value]
    return value


def _columns_of(rows: Any, columns: Iterable[str] | None = None) -> list[str]:
    if isinstance(rows, pd.DataFrame):
        return [str(c) for c in rows.columns]
    names: dict[str, None] = dict.fromkeys(columns or ())
    for row in rows or ():
        names.update(dict.fromkeys(row))
    return list(names)


def _shown_rows(rows: Any) -> Any:
    """Read-only cells: list values ("Đã duyệt", "Có") in the viewer's language; anything else as it is."""
    if isinstance(rows, pd.DataFrame):
        frame = rows.copy()
        for column in frame.columns:
            if frame[column].dtype == object:
                frame[column] = frame[column].map(_cell)
        return frame
    return [{k: _cell(v) for k, v in row.items()} for row in rows or ()]


def data_table(rows: Any, *, column_config: Mapping[str, Any] | None = None, empty_message: str = "Không có dữ liệu.",
               **kwargs: Any) -> list[dict[str, Any]]:  # fmt: skip
    if not is_english():
        return _core.data_table(rows, column_config=column_config, empty_message=empty_message, **kwargs)
    shown = _shown_rows(rows)
    config = _labels(_columns_of(rows), column_config, options=True)
    picked = _core.data_table(shown, column_config=config, empty_message=tr(empty_message), **kwargs)
    if not picked:
        return picked
    originals = rows.to_dict("records") if isinstance(rows, pd.DataFrame) else list(rows)
    translated = shown.to_dict("records") if isinstance(shown, pd.DataFrame) else shown
    back = []
    for row in picked:  # give the page its own rows back (untranslated values)
        index = next((i for i, t in enumerate(translated) if _same(t, row)), None)
        back.append(dict(originals[index]) if index is not None else row)
    return back


def _same(shown: Mapping[str, Any], picked: Mapping[str, Any]) -> bool:
    return all(_core_equal(shown.get(k), v) for k, v in picked.items())


def _core_equal(a: Any, b: Any) -> bool:
    if a is None or b is None:
        return a is None and b is None
    try:
        return bool(a == b)
    except (TypeError, ValueError):
        return False


def editable_table(rows: Any, *, key: str, columns: Iterable[str] | None = None,
                   column_config: Mapping[str, Any] | None = None, **kwargs: Any) -> list[dict[str, Any]]:  # fmt: skip
    """Edited cells are data: only the headers change language (the rows come back with their own column names)."""
    if is_english():
        column_config = _labels(_columns_of(rows, columns), column_config)
        if not isinstance(rows, pd.DataFrame):  # numbers written by ``format_number``: without its mark
            rows = [{k: v.replace(DONE, "") if isinstance(v, str) else v for k, v in r.items()} for r in rows or ()]
    return _core.editable_table(rows, key=key, columns=columns, column_config=column_config, **kwargs)


def frame_to_records(frame: pd.DataFrame) -> list[dict[str, Any]]:
    return _core.frame_to_records(frame)
