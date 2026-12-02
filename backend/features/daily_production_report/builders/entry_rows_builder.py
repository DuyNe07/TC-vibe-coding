"""Metrics of one unit -> rows of the entry table of Screen 1 (cells to fill + calculated rows, 4.2b)."""

from collections.abc import Collection, Mapping
from decimal import Decimal

from backend.core.base import BaseBuilder
from backend.features.daily_production_report.constants import DERIVED_ROWS, UNIT_FIELDS
from backend.features.daily_production_report.dto.entry_dto import EntryRowDTO
from backend.features.daily_production_report.models.enums import UnitCode


class EntryRowsBuilder(BaseBuilder[list[EntryRowDTO]]):
    def __init__(
        self, unit_code: UnitCode, metrics: Mapping[str, Decimal | None], breached: Collection[str] = ()
    ) -> None:
        self.unit_code = unit_code
        self.metrics = metrics
        self.breached = set(breached)

    def build(self) -> list[EntryRowDTO]:
        rows = []
        for field in UNIT_FIELDS[self.unit_code]:
            percent_key = f"pct__{field.field}"
            rows.append(
                EntryRowDTO(
                    field=field.field,
                    label=field.label,
                    group=field.group,
                    actual=self.metrics.get(field.field),
                    target=self.metrics.get(f"target__{field.field}"),
                    percent=self.metrics.get(percent_key),
                    unit=field.unit,
                    editable=True,
                    breach=bool({field.field, percent_key} & self.breached),
                    decimals=field.decimals,
                    is_percent=field.is_percent,
                    required=field.required,
                )
            )
        for derived in DERIVED_ROWS.get(self.unit_code, ()):
            keys = {key for key in (derived.actual_key, derived.percent_key) if key}
            rows.append(
                EntryRowDTO(
                    field=derived.actual_key or derived.percent_key or derived.label,
                    label=derived.label,
                    group=derived.group,
                    actual=self.metrics.get(derived.actual_key) if derived.actual_key else None,
                    target=self.metrics.get(derived.target_key) if derived.target_key else None,
                    percent=self.metrics.get(derived.percent_key) if derived.percent_key else None,
                    unit=derived.unit,
                    editable=False,
                    breach=bool(keys & self.breached),
                    decimals=2 if derived.unit == "$" else 0,
                    required=False,
                )
            )
        return rows
