"""Errors of an editable table, one line per wrong row: "Dòng <n>: <message>" (UC-12, UC-20, UC-21)."""

from collections.abc import Sequence

from backend.core.base import BaseBusiness, RuleViolation
from backend.core.exceptions import BusinessRuleViolation
from backend.features.so_tasks.exceptions import RowErrors

LINE_BREAK = "  \n"  # one line per row, also where the text is shown as Markdown


class RowErrorBusiness(BaseBusiness[RuleViolation]):
    def __init__(self) -> None:
        self.lines: list[RuleViolation] = []

    def add(self, number: int, violations: Sequence[RuleViolation]) -> None:
        if violations:
            text = " ".join(v.message for v in violations)
            first = violations[0]
            self.lines.append(
                RuleViolation(rule_code=first.rule_code, message=f"Dòng {number}: {text}", field=first.field)
            )

    def raise_if_any(self, error: type[BusinessRuleViolation] = RowErrors) -> None:
        if self.lines:
            raise error(self.lines, message=LINE_BREAK.join(v.message for v in self.lines))
