"""BR-10: an account is linked to the employee code of its owner only."""

from backend.core.base import BaseBusinessRule
from backend.features.attendance.models.name_match import NameMatch
from backend.shared.utils import normalize_key

SHORT_NAME = 2


class OwnCodeRule(BaseBusinessRule[NameMatch]):
    code = "BR-10"
    message = (
        "Mã này thuộc về một nhân viên khác tên với tài khoản của bạn. "
        "Hãy kiểm tra lại mã, hoặc nhờ quản trị viên gắn mã giúp."
    )
    field = "employee_code"

    def is_satisfied_by(self, target: NameMatch) -> bool:
        """Every word of the employee's name is in the name of the account ("Nguyễn Văn An (IT)"); an account written in
        two words ("Nguyễn An") needs the family and the given name."""
        account = normalize_key(target.account_name).split()
        employee = normalize_key(target.employee_name).split()
        if not employee:
            return True  # the files give no name for this code
        wanted = employee if len(account) > SHORT_NAME else [employee[0], employee[-1]]
        return all(word in account for word in wanted)

    def describe_violation(self, target: NameMatch) -> str:
        if not target.account_name.strip():
            return (
                "Tài khoản của bạn chưa có họ tên nên chưa đối chiếu được. Hãy nhờ quản trị viên gắn mã nhân viên giúp."
            )
        return self.message
