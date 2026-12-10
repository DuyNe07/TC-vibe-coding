"""Base of every page of the app (extension 2026-12-09): the header in the viewer's language, the "Tiếng Việt | English"
buttons in the side bar (UC-102), and the messages of errors in that language (BR-177).

Page names and menu groups are written "<tiếng Việt> · <English>" in the pages; the menu, the header and the links show
only the part of the viewer's language (BR-181, changed 2026-12-10 at the user's request: one language at a time)."""

from abc import ABCMeta
from typing import Any

import streamlit as raw_st

from backend.core.base import EmptyRequest
from backend.core.current_user import get_current_user
from backend.core.exceptions import AppError
from backend.core.gateway import gateway
from backend.features.woven_costing import WovenCostingController
from backend.features.woven_costing.dto.language_dto import AppLanguage, SetLanguageRequest
from frontend.core.base_page import BasePage
from frontend.core.components.header import page_header
from frontend.features.woven_costing.components.i18n import (
    LANGUAGE_KEY,
    bilingual,
    language,
    set_language,
    tr,
    tr_error,
)

APP_TITLE = "Tính giá vải dệt"
LANGUAGES = (AppLanguage.VI.value, AppLanguage.EN.value)


def _translated_errors(render: Any) -> Any:
    def run(self: BasePage) -> None:
        try:
            render(self)
        except AppError as exc:  # the shared error box shows it, in the viewer's language
            raise tr_error(exc) from None

    run.__name__, run.__doc__ = render.__name__, render.__doc__
    return run


def _ensure_language() -> None:
    """The menu is drawn before the page: read the user's kept language the first time it is needed (4.40)."""
    if LANGUAGE_KEY in raw_st.session_state or get_current_user() is None:
        return
    set_language(gateway.open(WovenCostingController).get_my_language(EmptyRequest()).language)


def _written(cls: type, name: str) -> str:
    """The name as written in the page ("Việc chờ tôi · My tasks")."""
    for klass in cls.__mro__:
        if name in klass.__dict__:
            return str(klass.__dict__[name])
    return ""


class _NamesInMyLanguage(ABCMeta):
    """``PageClass.title`` / ``PageClass.menu_group`` (read by the menu) give the part of the viewer's language."""

    @property
    def title(cls) -> str:
        _ensure_language()
        return bilingual(_written(cls, "title"))

    @property
    def menu_group(cls) -> str:
        _ensure_language()
        return bilingual(_written(cls, "menu_group"))


class WovenPage(BasePage, metaclass=_NamesInMyLanguage):
    """Every page of the app inherits it instead of ``BasePage``."""

    def __init_subclass__(cls, **kwargs: object) -> None:
        super().__init_subclass__(**kwargs)
        if "render" in cls.__dict__:
            cls.render = _translated_errors(cls.__dict__["render"])  # type: ignore[method-assign]

    def render_header(self) -> None:
        """Breadcrumb + title in the viewer's language; the two language buttons in the side bar (UC-102)."""
        self._load_language()
        from frontend.core.router import get_router

        router = get_router()
        manifest = router.registry.get(self.feature_key) if router else None
        title = type(self).title
        crumbs = [tr("Trang chủ")]
        if manifest:
            crumbs.append(tr(APP_TITLE))
            if manifest.pages and manifest.pages[0] is not type(self):
                crumbs.append(title)
        page_header(title, icon=self.icon, description=tr(self.description), breadcrumbs=crumbs)
        self._language_buttons()

    def link_to(self, page_cls: type[BasePage], label: str | None = None, icon: str | None = None) -> None:
        super().link_to(page_cls, label=tr(label) if label else bilingual(_written(page_cls, "title")), icon=icon)

    # ---- UC-102 ------------------------------------------------------------------------------------------------------
    def _load_language(self) -> None:
        """The language kept for the logged-in user (4.40), read again on every page so another device's choice shows."""
        if self.current_user is None:
            return
        chosen = gateway.open(WovenCostingController).get_my_language(EmptyRequest()).language
        if chosen != language():  # chosen on another device: redraw so the menu follows too
            set_language(chosen)
            raw_st.rerun()

    def _language_buttons(self) -> None:
        key = self.key("language")
        raw_st.session_state[key] = language().value

        def changed() -> None:
            picked = raw_st.session_state.get(key) or language().value
            gateway.open(WovenCostingController).set_my_language(SetLanguageRequest(language=AppLanguage(picked)))
            set_language(picked)

        with raw_st.sidebar:
            raw_st.segmented_control("Ngôn ngữ · Language", list(LANGUAGES), key=key, on_change=changed,
                                     required=True, width="stretch")  # fmt: skip
