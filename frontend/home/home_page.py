"""Home page (/home): the app launcher - one card per app the user may open. Opening an app shows its own menu.

The cards are arranged by the team in charge (``FeatureManifest.owner``) or by what the apps do (``.group``).
"""

from collections.abc import Callable

import streamlit as st

from backend.core.config import get_settings
from frontend.core.base_page import BasePage
from frontend.core.components import empty_state, page_header, panel
from frontend.core.feature_manifest import FeatureManifest
from frontend.core.router import get_router

ALL_GROUPS = "Tất cả"
OTHER = "Khác"
CARDS_PER_ROW = 3
# Builders write owner and group freely: the spellings of one team / one function meet here. Not listed = shown as it is.
TEAMS = {"PI - SO team": "Phòng SO"}
FUNCTIONS = {
    "Tính Giá Sợi": "Tính giá", "Kinh doanh Woven": "Tính giá", "Phòng SO": "Quản lý công việc", "Production": "Sản xuất",
}  # fmt: skip


def team_of(manifest: FeatureManifest) -> str:
    return TEAMS.get(manifest.owner, manifest.owner) or OTHER


def function_of(manifest: FeatureManifest) -> str:
    return FUNCTIONS.get(manifest.group, manifest.group) or OTHER


BY_TEAM, BY_FUNCTION = "Nhóm phụ trách", "Chức năng"
VIEWS: dict[str, Callable[[FeatureManifest], str]] = {BY_TEAM: team_of, BY_FUNCTION: function_of}


def arrange(manifests: list[FeatureManifest], view: str) -> dict[str, list[FeatureManifest]]:
    """Group -> its apps, the group with the most apps first."""
    groups: dict[str, list[FeatureManifest]] = {}
    for manifest in manifests:
        groups.setdefault(VIEWS[view](manifest), []).append(manifest)
    return dict(sorted(groups.items(), key=lambda item: (item[0] == OTHER, -len(item[1]))))


class HomePage(BasePage):
    title = "Trang chủ"
    icon = "🏠"

    def __init__(self) -> None:
        super().__init__("home")

    def render_header(self) -> None:
        count = len(get_router().features)
        page_header(get_settings().name, description=f"Chọn ứng dụng để bắt đầu. Bạn đang có {count} ứng dụng.")

    def render(self) -> None:
        router = get_router()
        self._render_load_errors()
        if not router.features:
            if router.registry.features:
                empty_state(
                    "Bạn chưa được cấp quyền ứng dụng nào.", "Liên hệ quản trị viên để được cấp quyền.", icon="🔒"
                )
            else:
                empty_state(
                    "Chưa có ứng dụng nào.",
                    "Yêu cầu AI: “Đọc docs/README.md rồi triển khai chức năng theo docs/business/<tên>.md”.",
                    icon="🧩",
                )
            return

        view, keyword, selected = BY_TEAM, "", ALL_GROUPS
        if len(router.features) > 1:
            view_col, search_col = st.columns([2, 3], vertical_alignment="bottom")
            view = view_col.segmented_control(
                "Xếp ứng dụng theo", list(VIEWS), default=BY_TEAM, required=True, key=self.key("view")
            )
            keyword = search_col.text_input(
                "Tìm ứng dụng", key=self.key("search"), placeholder="Nhập tên hoặc mô tả...", type="search"
            )
        groups = arrange(router.features, view)
        if len(groups) > 1:
            selected = st.pills(
                view, [ALL_GROUPS, *groups], default=ALL_GROUPS, required=True, key=self.key(f"group.{view}"),
                format_func=lambda g: g if g == ALL_GROUPS else f"{g} ({len(groups[g])})", label_visibility="collapsed",
            )  # fmt: skip

        shown = 0
        for group, manifests in groups.items():
            if selected not in (ALL_GROUPS, group):
                continue
            visible = [m for m in manifests if self._matches(m, keyword)]
            if not visible:
                continue
            shown += len(visible)
            if len(router.features) > 1:
                st.subheader(group, anchor=False)
            for start in range(0, len(visible), CARDS_PER_ROW):
                columns = st.columns(CARDS_PER_ROW)
                for column, manifest in zip(columns, visible[start : start + CARDS_PER_ROW], strict=False):
                    with column:
                        self._render_card(manifest, view)
        if shown == 0:
            empty_state("Không tìm thấy ứng dụng phù hợp.", "Thử từ khoá khác.", icon="🔍")

    def _render_card(self, manifest: FeatureManifest, view: str) -> None:
        router = get_router()
        with panel(
            f"{manifest.icon} {manifest.title}", description=manifest.description, key=f"tc-card-{manifest.key}"
        ):
            # the heading already says one of the two: the card says the other (no heading: the team)
            by_team = view == BY_TEAM and len(router.features) > 1
            other = f"Chức năng: {function_of(manifest)}" if by_team else f"Phụ trách: {team_of(manifest)}"
            st.badge(other, color="gray")
            if st.button("Mở ứng dụng", key=self.key(f"open.{manifest.key}"), type="primary", width="stretch"):
                st.switch_page(router.landing_page(manifest.key))

    def _render_load_errors(self) -> None:
        errors = get_router().registry.errors
        if not errors:
            return
        with st.expander(f"⚠️ {len(errors)} ứng dụng không tải được (các ứng dụng khác vẫn hoạt động)", expanded=True):
            for error in errors:
                st.markdown(f"**{error.feature_key}** - {error.message}")
                st.code(error.traceback, language="text")

    @staticmethod
    def _matches(manifest: FeatureManifest, keyword: str) -> bool:
        needle = keyword.strip().lower()
        return (
            not needle
            or needle in f"{manifest.title} {manifest.description} {team_of(manifest)} {function_of(manifest)}".lower()
        )
