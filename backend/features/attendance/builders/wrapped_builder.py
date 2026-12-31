"""PersonYear + the company -> the data the Wrapped pages draw (shape: frontend .../wrapped/mock.js)."""

from typing import Any

from backend.core.base import BaseBuilder


class WrappedDataBuilder(BaseBuilder[dict[str, Any]]):
    def __init__(self, year: int, name: str, facts: dict[str, Any]) -> None:
        self.year, self.name, self.facts = year, name, facts

    def build(self) -> dict[str, Any]:
        # a page whose value is None is left out by slides.js
        return {"year": self.year, "name": self.name, **self.facts}
