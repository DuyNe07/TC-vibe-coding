"""UC-15 Tạo yêu cầu tính giá."""

from backend.core.base import BaseService
from backend.features.yarn_costing.builders.dto_builders import yarn_dto
from backend.features.yarn_costing.business.access_business import AccessBusiness
from backend.features.yarn_costing.business.blend_business import BlendBusiness
from backend.features.yarn_costing.business.master_business import MasterBusiness
from backend.features.yarn_costing.business.name_business import YarnNameBusiness, collapse_spaces
from backend.features.yarn_costing.business.name_check_business import NameCheckBusiness, upper_name
from backend.features.yarn_costing.business.request_business import RequestBusiness
from backend.features.yarn_costing.constants import FACTORY_NAMES
from backend.features.yarn_costing.dto.request_dto import CreateYarnRequestRequest, YarnResponse
from backend.features.yarn_costing.models.enums import YarnOrigin, YarnStatus
from backend.features.yarn_costing.models.yarn import Yarn
from backend.features.yarn_costing.repositories.customer_name_repository import CustomerYarnNameRepository
from backend.features.yarn_costing.repositories.factory_data_loader import NAME_TABLES, PRICE_TABLES
from backend.features.yarn_costing.repositories.name_check_repository import (
    NamePartRepository,
    NameWordRepository,
    PendingWordRepository,
)
from backend.features.yarn_costing.repositories.packaging_type_repository import PackagingTypeRepository
from backend.features.yarn_costing.repositories.rate_version_repository import RateVersionRepository
from backend.features.yarn_costing.repositories.recalc_batch_repository import AuditLogRepository
from backend.features.yarn_costing.repositories.yarn_repository import YarnRepository

PACKAGING_MESSAGE = "Vui lòng chọn loại đóng gói đang dùng của xưởng."
CUSTOMER_MAX = 100
REASON_MAX = 500
MSG_LENGTH = "Khách hàng tối đa 100 ký tự, lý do tối đa 500 ký tự."


class CreateYarnRequestService(BaseService[CreateYarnRequestRequest, YarnResponse]):
    exclusive = (*PRICE_TABLES, *NAME_TABLES)

    def __init__(self, repository: YarnRepository | None = None) -> None:
        self.repository = repository or YarnRepository()
        self.access = AccessBusiness()
        self.names = YarnNameBusiness()
        self.requests = RequestBusiness()
        self.master = MasterBusiness()
        self.blends = BlendBusiness()

    def execute(self, request: CreateYarnRequestRequest) -> YarnResponse:
        factory = request.factory_code
        self.access.ensure_allowed(self.current_user, "UC-15", factory.value)
        name = upper_name(request.yarn_name)  # BR-101 (bổ sung 2026-11-11): tên lưu viết hoa
        parsed = self.names.analyze(name, factory.value)  # BR-120: mã cúi ở S4
        self.names.ensure_valid(parsed)
        yarns = self.repository.list_all()
        checks = NameCheckBusiness()
        standard, misspellings = NameWordRepository().lookups(checks.word_uses(yarns))
        name_check = checks.check(name, standard, misspellings)
        word_reason = checks.ensure_request_name(name_check, request.unknown_word_reason)
        version = RateVersionRepository().current(factory.value)
        packaging = {p.code: p for p in PackagingTypeRepository().for_factory(factory.value)}
        chosen = packaging.get(request.packaging_code.strip())
        sliver = bool(self.names.sliver_group(name, factory.value))  # BR-120: mã cúi không cần loại đóng gói
        if not (sliver and chosen is None):
            self.master.require(chosen is not None and self.master.is_selectable(chosen, version), PACKAGING_MESSAGE)
        customer = collapse_spaces(request.customer_name)
        reason = (request.duplicate_reason or "").strip()
        self.master.require(len(customer) <= CUSTOMER_MAX and len(reason) <= REASON_MAX, MSG_LENGTH)
        label = self.access.user_label(self.current_user)
        code = self.requests.next_base_code(factory, yarns)
        yarn = Yarn(
            factory_code=factory,
            yarn_code=code,
            base_code=code,
            yarn_name=name,
            yarn_group=parsed.yarn_group,
            count=parsed.count,
            loss_group_key=parsed.loss_group_key,
            technology=self.names.technology(name),
            is_compact=parsed.is_compact,
            packaging_code=chosen.code if chosen is not None else None,
            status=YarnStatus.CHO_XUONG_XEM,
            origin=YarnOrigin.YEU_CAU_SALES,
            requested_by=label,
            customer_name=customer,
            unknown_word_reason=word_reason,
            name_mode=request.name_mode,
        )
        self.requests.ensure_unique_name(yarn, yarns)
        # BR-78: a Trùng yarn in the chosen factory needs a reason
        _, same, _ = self.blends.suggest(name, yarns, CustomerYarnNameRepository().list_all(), factory.value)
        same_here = [s.yarn for s in same if s.yarn.factory_code == factory]
        self.blends.ensure_duplicate_reason(same_here, reason)
        if same_here:
            yarn = yarn.model_copy(update={"duplicate_reason": reason})
        self.repository.store(yarns, [yarn])
        if name_check.unknown:  # BR-104
            PendingWordRepository().record([u.word for u in name_check.unknown], code, label, word_reason)
        parts = NamePartRepository()
        new_group = checks.new_group(name, parts.list_all()) if parts.list_all() else None
        if new_group is not None:  # BR-102: a yarn group Sales typed that the builder does not know yet
            parts.add(new_group)
        AuditLogRepository().add(
            self.access.audit_entry(
                self.current_user,
                "UC-15",
                code,
                f"{name} / {yarn.packaging_code}" + (f" / khách {customer}" if customer else ""),
                yarn.duplicate_reason,
            )
        )
        self.logger.info("Yarn request %s created for %s (%s)", code, factory, name)
        return YarnResponse(
            message=f"Đã gửi yêu cầu {code} - {name} cho {FACTORY_NAMES[factory.value]}.",
            yarn=yarn_dto(yarn, packaging_name=chosen.name if chosen is not None else ""),
        )
