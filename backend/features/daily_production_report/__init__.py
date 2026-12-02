"""Feature "Báo cáo sản xuất hằng ngày". Business spec: docs/business/daily_production_report.md

Public API = the top layer only. Pages use: gateway.open(DailyProductionReportController)
Layers below (services, business, builders, repositories, models) are internal to this feature.
"""

from backend.features.daily_production_report.controllers.daily_production_report_controller import (
    DailyProductionReportController,
)

DEVELOPER = "thynguyen-lab"  # GitHub username of the developer: prefix of this feature's database tables

__all__ = ["DailyProductionReportController"]
