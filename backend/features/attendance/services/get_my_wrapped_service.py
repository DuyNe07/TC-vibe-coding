"""UC-10: the Wrapped the logged-in user has already created, if any."""

from backend.core.base import BaseService, EmptyRequest
from backend.core.profile import EmployeeProfileManager
from backend.features.attendance.constants import WRAPPED_VERSION, WRAPPED_YEAR
from backend.features.attendance.dto.wrapped_dto import MyWrappedResponse
from backend.features.attendance.models.wrapped import Wrapped
from backend.features.attendance.repositories.import_batch_repository import ImportBatchRepository
from backend.features.attendance.repositories.wrapped_repository import WrappedRepository


class GetMyWrappedService(BaseService[EmptyRequest, MyWrappedResponse]):
    def __init__(
        self, profiles: EmployeeProfileManager | None = None, batches: ImportBatchRepository | None = None,
        wrapped: WrappedRepository | None = None,
    ) -> None:  # fmt: skip
        self.profiles = profiles or EmployeeProfileManager()
        self.batches = batches or ImportBatchRepository()
        self.wrapped = wrapped or WrappedRepository()

    def execute(self, request: EmptyRequest) -> MyWrappedResponse:
        profile = self.profiles.own()
        if profile is None:
            return MyWrappedResponse()
        mine = self.wrapped.get(self.wrapped.id_of(WRAPPED_YEAR, profile.employee_code))
        if mine is None or not mine.opened or mine.version != WRAPPED_VERSION:  # an older shape cannot be drawn
            return MyWrappedResponse(employee_code=profile.employee_code)
        return MyWrappedResponse(
            employee_code=profile.employee_code, data=mine.data, data_date=mine.data_date,
            outdated=self._outdated(mine),
        )  # fmt: skip

    def _outdated(self, mine: Wrapped) -> bool:
        newest = self.batches.last_upload()
        return newest is not None and (mine.uploaded_at is None or mine.uploaded_at < newest)
