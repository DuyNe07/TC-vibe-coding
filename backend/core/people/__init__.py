"""The company's employees, as the HR files loaded in any app list them (shared by every app)."""

from backend.core.people.directory import Employee, EmployeeDirectory, EmployeeRepository, same_person

__all__ = ["Employee", "EmployeeDirectory", "EmployeeRepository", "same_person"]
