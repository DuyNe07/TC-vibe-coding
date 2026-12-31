"""The name on the account and the name behind the employee code."""

from backend.core.base import BaseValueObject


class NameMatch(BaseValueObject):
    account_name: str
    employee_name: str
