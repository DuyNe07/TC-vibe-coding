"""UC-111 Xem hệ số theo khách hàng (2026-12-25, 4.7a)."""

from datetime import date

from backend.core.base import BaseService, EmptyRequest
from backend.features.woven_costing.builders.dto_builders import MasterRowsBuilder
from backend.features.woven_costing.dto.customer_factor_dto import CustomerFactorListResponse, FactorCustomerDTO
from backend.features.woven_costing.repositories.master_repository import CustomerFactorRepository, CustomerRepository
from backend.features.woven_costing.repositories.norm_repository import NormSetRepository


class ListCustomerFactorsService(BaseService[EmptyRequest, CustomerFactorListResponse]):
    def __init__(self, repository: CustomerFactorRepository | None = None, today: date | None = None) -> None:
        self.repository = repository or CustomerFactorRepository()
        self.today = today or date.today()

    def execute(self, request: EmptyRequest) -> CustomerFactorListResponse:
        customers = CustomerRepository()
        rows = MasterRowsBuilder().customer_factors(self.repository.with_names(customers))
        norms = NormSetRepository().effective_on(self.today)
        materials = [n.material for n in norms.tables.size_norms] if norms else []
        self.logger.info("UC-111 %s customer factor tables", len(rows))
        return CustomerFactorListResponse(
            rows=rows,
            customers=[FactorCustomerDTO(id=c.id, name=c.name) for c in customers.sorted_by_name() if c.active],
            size_materials=list(dict.fromkeys(materials)),
        )
