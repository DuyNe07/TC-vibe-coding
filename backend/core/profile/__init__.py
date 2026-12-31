"""Who an account is in the company: employee code + e-mail (one profile per account, shared by every app)."""

from backend.core.profile.employee_profile import (
    EmployeeProfile,
    EmployeeProfileManager,
    EmployeeProfileRepository,
    clean_employee_code,
)

__all__ = ["EmployeeProfile", "EmployeeProfileManager", "EmployeeProfileRepository", "clean_employee_code"]
