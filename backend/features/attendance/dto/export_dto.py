"""UC-09: Excel report of a period."""

from backend.core.base import BaseRequestDTO


class ExportOverviewRequest(BaseRequestDTO):
    period_key: str
    team: str = ""
