"""Feature "Chấm công". Business spec: docs/business/attendance.md

Public API = the top layer only. Pages use: gateway.open(AttendanceController)
Layers below (services, business, builders, repositories, models) are internal to this feature.
"""

from backend.features.attendance.controllers.attendance_controller import AttendanceController

DEVELOPER = "DuyNe07"  # GitHub username of the developer: prefix of this feature's database tables

__all__ = ["AttendanceController"]
