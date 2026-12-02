"""Cell rules BR-13..BR-17 (section 7)."""

from backend.core.base import BaseBusinessRule
from backend.features.daily_production_report.models.enums import UnitCode
from backend.features.daily_production_report.models.field_value import EntryValues, FieldValue


class NonNegativeRule(BaseBusinessRule[FieldValue]):
    code = "BR-13"
    message = "Ô phải là số lớn hơn hoặc bằng 0."

    def is_satisfied_by(self, target: FieldValue) -> bool:
        value = target.value
        if value is None:
            return not target.field.required
        if value < 0:
            return False
        return not (target.strict_integer and target.field.decimals == 0 and value != value.to_integral_value())

    def describe_violation(self, target: FieldValue) -> str:
        return f'Ô "{target.field.label}" phải là số lớn hơn hoặc bằng 0.'


class PercentRangeRule(BaseBusinessRule[FieldValue]):
    code = "BR-14"
    message = "Ô phải trong khoảng 0 đến 100."

    def is_satisfied_by(self, target: FieldValue) -> bool:
        return not target.field.is_percent or target.value is None or 0 <= target.value <= 100

    def describe_violation(self, target: FieldValue) -> str:
        return f'Ô "{target.field.label}" phải trong khoảng 0 đến 100.'


class MachineTotalRule(BaseBusinessRule[FieldValue]):
    code = "BR-15"
    message = "Số máy lớn hơn tổng máy."

    def is_satisfied_by(self, target: FieldValue) -> bool:
        if target.field.max_item is None or target.value is None or target.machine_total is None:
            return True
        return target.value <= target.machine_total

    def describe_violation(self, target: FieldValue) -> str:
        value, total = target.value, target.machine_total
        return f'Ô "{target.field.label}" ({value.normalize():f}) lớn hơn tổng máy ({total.normalize():f}).'  # type: ignore[union-attr]


class SewingPositiveRule(BaseBusinessRule[FieldValue]):
    code = "BR-17"
    message = "Ô phải lớn hơn 0 (giờ làm tối đa 24)."

    def is_satisfied_by(self, target: FieldValue) -> bool:
        field, value = target.field, target.value
        if not field.positive or value is None:
            return True
        return value > 0 and (field.max_value is None or value <= field.max_value)

    def describe_violation(self, target: FieldValue) -> str:
        return f'Ô "{target.field.label}" phải lớn hơn 0 (giờ làm tối đa 24).'


class AGradeRule(BaseBusinessRule[EntryValues]):
    code = "BR-16"
    message = "Hàng loại A không được lớn hơn sản lượng."
    field = "a_grade_m"

    def is_satisfied_by(self, target: EntryValues) -> bool:
        if target.unit_code != UnitCode.WEAVING:
            return True
        a_grade, output = target.values.get("a_grade_m"), target.values.get("output_m")
        return a_grade is None or output is None or a_grade <= output
