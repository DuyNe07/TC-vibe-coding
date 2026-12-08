"""Fix 2026-12-07 (3): the dyeing job order showed several greyed "Trả lại / Hủy phiếu" boxes that could not be pressed.

A folded box (st.expander) given its own `key` stays on the page as a dead grey copy after a rerun (Streamlit 1.64)
when the boxes above it change (Nháp -> Chờ duyệt), so the unit head pressed a copy and could not return the order with
a reason. The screens whose layout changes with the status must not give a folded box a key (read as text: backend
tests never import the screens). "Tải danh sách khách hàng" keeps its key: it reads its own open state and always sits
at the same place."""

import re
from pathlib import Path

SCREENS = Path(__file__).resolve().parents[4] / "frontend" / "features" / "woven_costing"
# the call up to its closing "):", over several lines when it is split
KEYED_EXPANDER = re.compile(r"st\.expander\((?:(?!\):).)*?\bkey=", re.DOTALL)


def test_no_folded_box_has_its_own_key() -> None:
    found = []
    for path in sorted(SCREENS.rglob("*.py")):
        if path.name == "customer_page.py":
            continue
        source = path.read_text(encoding="utf-8")
        found += [f"{path.name}:{source.count(chr(10), 0, m.start()) + 1}" for m in KEYED_EXPANDER.finditer(source)]
    assert found == []
