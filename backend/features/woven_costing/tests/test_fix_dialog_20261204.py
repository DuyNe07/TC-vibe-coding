"""Fix 2026-12-04: "Duyệt tất cả các dòng còn lại" (Duyệt giá ngành) showed "too many values to unpack".

The confirmation dialog expects its action to give back (message, warnings). Four actions gave back the whole response
of the controller instead (department review x2, Việc chờ tôi "Trả lại", Yêu cầu báo giá "Từ chối"): the work was
saved but the dialog crashed. The pages are read as text here (the backend never imports the frontend).
"""

import ast
from pathlib import Path

UI = Path(__file__).resolve().parents[4] / "frontend" / "features" / "woven_costing"
ACTION_POSITION = 5  # confirm_dialog(state, key, title, question, confirm_label, action, ...)


def _actions(tree: ast.AST) -> list[ast.Lambda]:
    found = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and getattr(node.func, "id", None) == "confirm_dialog":
            action = node.args[ACTION_POSITION] if len(node.args) > ACTION_POSITION else None
            action = action or next((k.value for k in node.keywords if k.arg == "action"), None)
            if isinstance(action, ast.Lambda):
                found.append(action)
    return found


def _gives_raw_response(action: ast.Lambda) -> bool:
    """``lambda _: feature.xxx(...)`` (a controller call not wrapped by with_mail / a tuple) is the bug."""
    body = action.body
    return (
        isinstance(body, ast.Call)
        and isinstance(body.func, ast.Attribute)
        and getattr(body.func.value, "id", None) == "feature"
    )


def test_every_confirm_dialog_action_gives_message_and_warnings() -> None:
    files = sorted(UI.rglob("*.py"))
    assert files, UI
    wrong, checked = [], 0
    for path in files:
        for action in _actions(ast.parse(path.read_text(encoding="utf-8"))):
            checked += 1
            if _gives_raw_response(action):
                wrong.append(f"{path.relative_to(UI)}:{action.lineno}")
    assert checked >= 10
    assert wrong == []
