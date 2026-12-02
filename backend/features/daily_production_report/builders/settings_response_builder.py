"""UC-26: stored settings (or the initial values of section 4) -> the tables of Screen 5."""

from collections.abc import Mapping, Sequence
from datetime import date
from decimal import Decimal

from backend.core.base import BaseBuilder
from backend.features.daily_production_report.constants import (
    FIRST_DAY,
    TARGET_ITEMS,
    THRESHOLDS,
    UNIT_BY_CODE,
)
from backend.features.daily_production_report.dto.settings_dto import (
    FixedTargetRowDTO,
    HolidayRowDTO,
    MailSettingsDTO,
    NoteTemplateRowDTO,
    SettingsResponse,
    ThresholdRowDTO,
)
from backend.features.daily_production_report.models.breach import ThresholdSetting
from backend.features.daily_production_report.models.fixed_target import FixedTarget
from backend.features.daily_production_report.models.holiday import Holiday
from backend.features.daily_production_report.models.mail_settings import MailSettings
from backend.features.daily_production_report.models.note_template import NoteTemplate


class SettingsResponseBuilder(BaseBuilder[SettingsResponse]):
    def __init__(
        self,
        today: date,
        targets: Sequence[FixedTarget],
        thresholds: Mapping[str, ThresholdSetting],
        templates: Sequence[NoteTemplate],
        holidays: Sequence[Holiday],
        mail: MailSettings,
    ) -> None:
        self.today = today
        self.targets = targets
        self.thresholds = thresholds
        self.templates = templates
        self.holidays = holidays
        self.mail = mail

    def _history(self) -> list[FixedTargetRowDTO]:
        """Every value with its effective date: the initial values (01/01/2026) unless overwritten, then the rows."""
        stored = {(t.unit_code, t.item_code, t.effective_from): t for t in self.targets}
        rows = []
        for item in TARGET_ITEMS:
            if (item.unit_code, item.item_code, FIRST_DAY) not in stored:
                rows.append(self._row(item.unit_code, item.item_code, item.default, FIRST_DAY, "", None))
        rows += [self._row(t.unit_code, t.item_code, t.value, t.effective_from, t.updated_by, t) for t in self.targets]
        order = {(i.unit_code.value, i.item_code): n for n, i in enumerate(TARGET_ITEMS)}
        return sorted(rows, key=lambda r: (order.get((r.unit_code, r.item_code), 999), r.effective_from or FIRST_DAY))

    @staticmethod
    def _row(
        unit_code: str, item_code: str, value: Decimal, effective: date, by: str, stored: FixedTarget | None
    ) -> FixedTargetRowDTO:
        label = next(
            (i.label for i in TARGET_ITEMS if i.unit_code == unit_code and i.item_code == item_code), item_code
        )
        return FixedTargetRowDTO(
            unit_code=str(unit_code),
            unit_name=UNIT_BY_CODE[unit_code].name,  # type: ignore[index]
            item_code=item_code,
            item_label=label,
            value=value,
            effective_from=effective,
            updated_by=by,
            updated_at=stored.updated_at if stored else None,
        )

    def _current(self, history: list[FixedTargetRowDTO]) -> list[FixedTargetRowDTO]:
        """BR-61: the value in force today of every target."""
        current: dict[tuple[str, str], FixedTargetRowDTO] = {}
        for row in history:
            if row.effective_from and row.effective_from <= self.today:
                key = (row.unit_code, row.item_code)
                if key not in current or (current[key].effective_from or FIRST_DAY) <= row.effective_from:
                    current[key] = row
        return list(current.values())

    def build(self) -> SettingsResponse:
        history = self._history()
        thresholds = [
            ThresholdRowDTO(
                key=t.key,
                rule_code=t.rule_code,
                unit_name=t.unit_name,
                indicator=t.indicator,
                comparison=t.comparison.value,
                value=self.thresholds[t.key].value,
                active=self.thresholds[t.key].active,
                value_unit=t.value_unit,
            )
            for t in THRESHOLDS
        ]
        templates = [
            NoteTemplateRowDTO(
                id=t.id or None, text=t.text, unit_code=t.unit_code.value if t.unit_code else None, active=t.active
            )
            for t in self.templates
        ]
        holidays = [
            HolidayRowDTO(holiday_date=h.holiday_date, name=h.name)
            for h in sorted(self.holidays, key=lambda h: h.holiday_date)
        ]
        mail = MailSettingsDTO(
            greeting=self.mail.greeting,
            intro_template=self.mail.intro_template,
            closing=self.mail.closing,
            signature=self.mail.signature,
        )
        return SettingsResponse(
            targets=self._current(history),
            target_history=history,
            thresholds=thresholds,
            templates=templates,
            holidays=holidays,
            mail=mail,
        )
