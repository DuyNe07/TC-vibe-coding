"""Fix 2026-12-08 (Prompt 3): "Tải costsheet từ Excel" crashed (AttributeError: 'list' object has no attribute
'customers') as soon as the file had no usable customer (BR-161): inside ``_excel_import`` the name ``options`` (the
lists of the app, needed by the customer box) was reused for the costing sheets of the file.

Read as text: backend tests never import the screens. A screen function that receives ``options`` must not assign the
name again before the customer box uses it."""

import ast
from pathlib import Path

SCREENS = Path(__file__).resolve().parents[4] / "frontend" / "features" / "woven_costing"


def _uses_app_lists(function: ast.FunctionDef) -> bool:
    """``options.<list>`` read, or ``options`` handed to the customer box."""
    for node in ast.walk(function):
        if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name) and node.value.id == "options":
            return True
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "customer_box"
                and any(isinstance(a, ast.Name) and a.id == "options" for a in node.args)):  # fmt: skip
            return True
    return False


def _reassigned_options(source: str) -> list[str]:
    found = []
    for node in ast.walk(ast.parse(source)):
        if not isinstance(node, ast.FunctionDef) or "options" not in [a.arg for a in node.args.args]:
            continue
        if not _uses_app_lists(node):
            continue  # a helper whose "options" is a plain list of choices
        for inner in ast.walk(node):
            targets = inner.targets if isinstance(inner, ast.Assign) else []
            if any(isinstance(t, ast.Name) and t.id == "options" for t in targets):
                found.append(f"{node.name}:{inner.lineno}")
    return found


def test_the_lists_of_the_app_are_never_overwritten_on_a_screen() -> None:
    found = []
    for path in sorted(SCREENS.rglob("*.py")):
        found += [f"{path.name}:{f}" for f in _reassigned_options(path.read_text(encoding="utf-8"))]
    assert found == []


def test_the_check_sees_the_old_mistake() -> None:
    old = "def _excel_import(self, feature, options):\n    options = []\n    customer_box(options)\n"
    assert _reassigned_options(old) == ["_excel_import:2"]
