"""Tab "Nhuộm" / "Chi tiết dòng" (extension 2026-11-30): the plant's process reference of the article (UC-54, BR-107)
and the button "Lấy công đoạn từ Process reference" (UC-55, BR-109)."""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from backend.features.woven_costing import WovenCostingController
from backend.features.woven_costing.dto.process_ref_dto import (
    ProcessRefRequest,
    ProcessRefResponse,
    SuggestStagesRequest,
    SuggestStagesResponse,
)
from frontend.core.base_page import BasePage
from frontend.features.woven_costing.components.errors import attempt
from frontend.features.woven_costing.components.flash import set_flash
from frontend.features.woven_costing.components.i18n import st

LABEL = "Process reference"
BUTTON = "Lấy công đoạn từ Process reference"
# fix 2026-12-01: set when the button added rows; the page then recalculates even when the rows equal those of the
# current results (rows deleted by hand and taken again), so the tables are drawn again with the added rows
FORCE_CALC = "pr.force_calc"


@dataclass
class ProcessRefView:
    reference: ProcessRefResponse
    suggest: Callable[[dict[str, Any]], SuggestStagesResponse | None] | None = None  # None = read only


def process_ref_view(
    feature: WovenCostingController, code: str, oc_no: str, *, job: bool, norm_set_code: str, editable: bool
) -> ProcessRefView:
    """Costsheet: fabric code (may be the first 10 characters of the article); dyeing job line: item code."""
    by_prefix = not job
    reference = feature.get_process_reference(ProcessRefRequest(code=code, oc_no=oc_no, by_prefix=by_prefix))

    def suggest(values: dict[str, Any]) -> SuggestStagesResponse | None:
        request = SuggestStagesRequest(
            code=code,
            oc_no=oc_no,
            by_prefix=by_prefix,
            job=job,
            norm_set_code=norm_set_code,
            dye_material=values.get("dye_material") or "",
            extra_stages=values.get("extra_stages") or [],
            special_features=values.get("special_features") or [],
            outsourcing_lines=values.get("outsourcing_lines") or [],
        )
        return attempt(lambda: feature.suggest_process_stages(request))

    return ProcessRefView(reference=reference, suggest=suggest if editable else None)


def _when(value: Any) -> str:
    return f"{value:%d/%m/%Y}" if value is not None else ""


def process_ref_lines(view: ProcessRefView) -> None:
    """BR-107: one line per process (plant wording kept) with the OC, the date and how many rows use it."""
    refs = view.reference.references
    if not refs:
        st.markdown(f"**{LABEL}:** {view.reference.message}")
        return

    def detail(ref: Any) -> str:
        bits = [f"OC {ref.oc_no}" if ref.oc_no else "", f"ngày {_when(ref.process_date)}" if ref.process_date else "",
                f"{ref.count} lần"]  # fmt: skip
        return ", ".join(b for b in bits if b)

    if len(refs) == 1:
        st.markdown(f"**{LABEL}:** {refs[0].process}  \n:gray[({detail(refs[0])})]")
        return
    st.markdown(f"**{LABEL}** ({len(refs)} quy trình, mới nhất trước; nút bên dưới lấy quy trình đầu tiên):")
    for ref in refs:
        st.markdown(f"- {ref.process}  \n  :gray[({detail(ref)})]")


def suggest_button(view: ProcessRefView | None, key: str, ready: bool) -> bool:
    """Shown when the sheet may be edited, a dyeing material is chosen and the article has a process reference."""
    if view is None or view.suggest is None or not ready or not view.reference.references:
        return False
    return st.button(BUTTON, icon=":material/playlist_add:", key=key)


def apply_suggestion(page: BasePage, view: ProcessRefView, values: dict[str, Any]) -> dict[str, Any]:
    """UC-55: the tables of ``values`` with the stages added (the page recalculates, nothing is saved)."""
    if view.suggest is None:
        return values
    answer = view.suggest(values)
    if answer is None:
        return values
    if answer.added_count == 0:
        st.info(answer.message, icon="ℹ️")
        return values
    set_flash(page.state, answer.message)
    page.state.set(FORCE_CALC, True)
    tables = {
        "extra_stages": [s.model_dump() for s in answer.extra_stages],
        "special_features": [f.model_dump() for f in answer.special_features],
        "outsourcing_lines": [o.model_dump() for o in answer.outsourcing_lines],
    }
    return {**values, **{k: v for k, v in tables.items() if k in values}}  # a job line has no "Gia công ngoài"
