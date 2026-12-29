"""UC-73 Lưu bảng đơn giá hóa chất (phase 2, 2026-12-03, BR-132)."""

from typing import Any

from backend.core.base import BaseService
from backend.core.exceptions import AppError
from backend.features.woven_costing.builders.quote_file_builders import ChemicalPriceFileReaderBuilder
from backend.features.woven_costing.business.access_business import AccessBusiness
from backend.features.woven_costing.business.chemical_price_business import ChemicalPriceBusiness
from backend.features.woven_costing.business.chemical_quote_business import ChemicalQuoteBusiness
from backend.features.woven_costing.business.email_business import EmailBusiness
from backend.features.woven_costing.business.master_business import MasterBusiness
from backend.features.woven_costing.dto.common_dto import MessageResponse
from backend.features.woven_costing.dto.quote_dto import PriceFileRequest
from backend.features.woven_costing.exceptions import WovenFileError
from backend.features.woven_costing.models.chemical_price import ChemicalPriceList, seed_blends
from backend.features.woven_costing.models.enums import QuoteStatus, RoleCode
from backend.features.woven_costing.repositories.email_data import notify, outcome_texts
from backend.features.woven_costing.repositories.quote_data import norm_set_on, price_lists, quote_versions, rate_on
from backend.features.woven_costing.repositories.quote_repository import ChemicalPriceListRepository


class SaveChemicalPricesService(BaseService[PriceFileRequest, MessageResponse]):
    exclusive = (ChemicalPriceListRepository,)

    def __init__(self, mailer: Any = None) -> None:
        self._mailer = mailer

    def execute(self, request: PriceFileRequest) -> MessageResponse:
        access = AccessBusiness()
        user = self.current_user
        access.ensure_use_case(user, "UC-73")
        MasterBusiness().ensure_file(request.file)
        business = ChemicalPriceBusiness()
        lists = price_lists()
        business.ensure_unique_date(request.effective_from, lists)
        rate = request.exchange_rate or rate_on(request.effective_from)
        if not rate:
            raise WovenFileError("Vui lòng nhập tỷ giá để đổi các đơn giá USD.")
        rows, _, errors = business.rows(ChemicalPriceFileReaderBuilder(request.file).build(), rate)
        business.ensure_file(errors)
        current = business.effective(lists, request.effective_from)
        code = business.next_code(request.effective_from, lists)
        saved = ChemicalPriceListRepository().add(ChemicalPriceList(
            price_list_code=code, effective_from=request.effective_from, exchange_rate=rate,
            file_name=request.file.filename, note=request.note, uploaded_by=access.username(user),
            uploaded_by_name=access.display_name(user), rows=rows,
            blends=current.blends if current is not None else seed_blends(),
        ))  # fmt: skip
        self.logger.info("UC-73 chemical price list %s saved (%s rows)", code, len(rows))
        emails = EmailBusiness()  # BR-148 E-11 with the approved quotes whose price changes (like UC-79)
        notice = emails.price_list_new(code, request.effective_from, len(rows), self._changes(saved))
        self.end_exclusive()  # everything is stored: a slow mail server keeps nobody waiting
        outcome = notify(self._mailer or self.mailer, emails.resolve, notice,
                         lambda book: emails.holders(book, (RoleCode.TCDN_BAO_GIA_HC.value,
                                                            RoleCode.TRUONG_NGANH_TCDN.value)),
                         access.username(user), access.display_name(user))  # fmt: skip
        note, warning = outcome_texts([outcome])
        return MessageResponse(message=f"Đã lưu bảng đơn giá hóa chất {code}: {len(rows)} hóa chất, hiệu lực từ "
                                       f"{request.effective_from:%d/%m/%Y}.", email_note=note,
                               email_warning=warning)  # fmt: skip

    def _changes(self, price_list: ChemicalPriceList) -> int:
        """Approved chemical quotes in use whose price changes when priced with the new list."""
        try:
            norms = norm_set_on(price_list.effective_from)
            business = ChemicalQuoteBusiness()
            latest = [v[-1] for v in quote_versions().values()]
            return sum(1 for q in latest if q.status == QuoteStatus.APPROVED and business.calculate(
                q, price_list, price_list.exchange_rate, norms.tables).price_vnd != q.result.price_vnd)  # fmt: skip
        except AppError as exc:  # no norm set yet: the e-mail still goes, without the count
            self.logger.info("UC-73 changed quotes not counted: %s", exc)
            return 0
