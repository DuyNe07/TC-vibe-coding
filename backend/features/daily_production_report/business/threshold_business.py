"""Note thresholds BR-30..BR-46: which metric of an entry needs an English explanation."""

from collections.abc import Iterable, Mapping
from decimal import Decimal

from backend.core.base import BaseBusiness
from backend.core.exceptions import BusinessRuleViolation
from backend.features.daily_production_report.business.number_text import round_half_up, vn_number, vn_plain
from backend.features.daily_production_report.constants import THRESHOLDS
from backend.features.daily_production_report.models.breach import Breach, ThresholdSetting
from backend.features.daily_production_report.models.catalog import ThresholdDef
from backend.features.daily_production_report.models.enums import Comparison, UnitCode
from backend.features.daily_production_report.models.note_threshold import NoteThreshold

BREACH_SUFFIX = "Vui lòng ghi chú lý do bằng tiếng Anh trước khi gửi."


def show_value(value: Decimal, value_unit: str, decimals: int) -> str:
    """Vietnamese text of a metric / threshold: 67,7% / $19,50 / 8,79 giờ / 3 máy."""
    if value_unit == "%":
        return f"{vn_number(value, decimals)}%"
    if value_unit == "$":
        return f"${vn_number(value, decimals)}"
    return f"{vn_number(value, decimals)} {value_unit}"


class ThresholdBusiness(BaseBusiness[Mapping[str, Decimal | None]]):
    def settings(self, stored: Iterable[NoteThreshold]) -> dict[str, ThresholdSetting]:
        """Values in force: stored rows, defaults of 4.6 / section 7 for the others."""
        result = {t.key: ThresholdSetting(key=t.key, value=t.default, active=True) for t in THRESHOLDS}
        for row in stored:
            if row.key in result:
                result[row.key] = ThresholdSetting(key=row.key, value=row.value, active=row.active)
        return result

    def is_breached(self, value: Decimal, comparison: Comparison, threshold: Decimal) -> bool:
        """BR-30: "below" = strictly smaller; "above" / "more than" = strictly greater (equal never breaches)."""
        if comparison == Comparison.BELOW:
            return value < threshold
        return value > threshold

    def breaches(
        self,
        unit_code: UnitCode,
        metrics: Mapping[str, Decimal | None],
        settings: Mapping[str, ThresholdSetting],
    ) -> list[Breach]:
        """BR-31..BR-46: active thresholds of the unit breached by the metrics ("-" values are not checked)."""
        found: list[Breach] = []
        for definition in THRESHOLDS:
            setting = settings.get(definition.key)
            if setting is None or not setting.active:
                continue
            for item in definition.metrics:
                raw = metrics.get(item.metric) if item.unit_code == unit_code else None
                if raw is None:
                    continue
                value = round_half_up(raw, definition.decimals)
                if self.is_breached(value, definition.comparison, setting.value):
                    found.append(self._breach(definition, item.metric, item.label, value, setting.value))
        return found

    @staticmethod
    def _breach(definition: ThresholdDef, metric: str, label: str, value: Decimal, threshold: Decimal) -> Breach:
        unit = definition.value_unit
        shown_threshold = {"%": f"{vn_plain(threshold)}%", "$": f"${vn_plain(threshold)}"}.get(
            unit, f"{vn_plain(threshold)} {unit}"
        )
        message = (
            f"{label} là {show_value(value, unit, definition.decimals)}, vượt ngưỡng "
            f"({definition.comparison.value} {shown_threshold})."
        )
        return Breach(
            rule_code=definition.rule_code,
            metric=metric,
            label=label,
            value=value,
            threshold=threshold,
            comparison=definition.comparison,
            value_unit=unit,
            decimals=definition.decimals,
            message=message,
        )

    def ensure_note_when_breached(self, breaches: list[Breach], note: str) -> None:
        """BR-30: at least one breach and an empty note -> the numbers cannot be sent."""
        if breaches and not note.strip():
            text = " ".join(breach.message for breach in breaches)
            raise BusinessRuleViolation(message=f"{text} {BREACH_SUFFIX}")
