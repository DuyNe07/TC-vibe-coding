"""BR-10: an account is linked to the employee code of its owner only."""

from backend.core.base import BaseBusinessRule
from backend.core.people import same_person
from backend.features.attendance.models.name_match import NameMatch


class OwnCodeRule(BaseBusinessRule[NameMatch]):
    code = "BR-10"
    message = (
        "Mã này thuộc về một nhân viên khác tên với tài khoản của bạn. "
        "Hãy kiểm tra lại mã, hoặc nhờ quản trị viên gắn mã giúp."
    )
    field = "employee_code"

    def is_satisfied_by(self, target: NameMatch) -> bool:
        """The files may give no name for a code: nothing to compare."""
        return not target.employee_name.strip() or same_person(target.account_name, target.employee_name)

    def describe_violation(self, target: NameMatch) -> str:
        if not target.account_name.strip():
            return (
                "Tài khoản của bạn chưa có họ tên nên chưa đối chiếu được. Hãy nhờ quản trị viên gắn mã nhân viên giúp."
            )
        return self.message
