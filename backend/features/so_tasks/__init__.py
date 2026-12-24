"""Feature "Công việc phòng SO". Business spec: docs/business/so_tasks.md

Public API = the top layer only. Pages use: gateway.open(SoTasksController)
Layers below (services, business, builders, repositories, models) are internal to this feature.
"""

from backend.features.so_tasks.controllers.so_tasks_controller import SoTasksController

DEVELOPER = "Xuan2894"  # GitHub username of the developer: prefix of this feature's database tables

__all__ = ["SoTasksController"]
