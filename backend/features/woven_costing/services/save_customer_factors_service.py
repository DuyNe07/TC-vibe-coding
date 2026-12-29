"""UC-111 Quản lý hệ số theo khách hàng (thêm / sửa / ngừng dùng, không xóa hẳn; 2026-12-25, BR-225)."""

from backend.core.base import BaseService, ensure_unchanged
from backend.features.woven_costing.business.access_business import AccessBusiness
from backend.features.woven_costing.business.customer_factor_business import CustomerFactorBusiness
from backend.features.woven_costing.dto.common_dto import MessageResponse
from backend.features.woven_costing.dto.customer_factor_dto import SaveCustomerFactorsRequest
from backend.features.woven_costing.models.master import CustomerFactorLine, CustomerFactorTable
from backend.features.woven_costing.repositories.master_repository import CustomerFactorRepository, CustomerRepository
from backend.features.woven_costing.repositories.norm_repository import NormSetRepository


class SaveCustomerFactorsService(BaseService[SaveCustomerFactorsRequest, MessageResponse]):
    exclusive = (CustomerFactorRepository,)

    def __init__(self, repository: CustomerFactorRepository | None = None) -> None:
        self.repository = repository or CustomerFactorRepository()

    def execute(self, request: SaveCustomerFactorsRequest) -> MessageResponse:
        AccessBusiness().ensure_use_case(self.current_user, "UC-111")
        business = CustomerFactorBusiness()
        stored = self.repository.get_or_raise(request.id) if request.id else None
        if stored is not None:
            ensure_unchanged(request.data_stamp, [stored])
        found = CustomerRepository().get(request.customer_id) if request.customer_id else None
        customer = business.ensure_customer(found, stored)
        # the materials already stored stay accepted when a newer norm set no longer has them
        known = [n.material for s in NormSetRepository().list_with_seed() for n in s.tables.size_norms]
        lines = [(x.stage, x.cost_item, x.multiplier, x.size_materials, x.max_ends) for x in request.lines]
        business.ensure_lines(len(request.sale_forms), lines, known)
        values = request.model_dump(exclude={"id", "lines", "data_stamp"}) | {
            "lines": [CustomerFactorLine(**x.model_dump()) for x in request.lines]
        }
        wanted = stored.model_copy(update=values) if stored else CustomerFactorTable(**values)
        business.ensure_date_free(wanted, customer, self.repository.list_all())
        if stored:
            self.repository.update(wanted)
        else:
            self.repository.add(wanted)
        self.logger.info("UC-111 factors of %s from %s: %s lines, forms=%s, active=%s", customer.name,
                         request.effective_from, len(lines), request.sale_forms, request.active)  # fmt: skip
        return MessageResponse(message=f"Đã lưu hệ số của khách {customer.name}.")
