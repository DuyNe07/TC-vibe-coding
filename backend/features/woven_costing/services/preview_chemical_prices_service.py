"""UC-72 Kiểm tra file đơn giá hóa chất (chưa lưu) (phase 2, 2026-12-03, BR-132)."""

from backend.core.base import BaseService
from backend.features.woven_costing.builders.quote_file_builders import ChemicalPriceFileReaderBuilder
from backend.features.woven_costing.business.access_business import AccessBusiness
from backend.features.woven_costing.business.chemical_price_business import ChemicalPriceBusiness, chemical_key
from backend.features.woven_costing.business.master_business import MasterBusiness
from backend.features.woven_costing.dto.quote_dto import (
    ChemicalRowDTO,
    PriceChangeDTO,
    PriceFilePreviewResponse,
    PriceFileRequest,
)
from backend.features.woven_costing.exceptions import WovenFileError
from backend.features.woven_costing.models.enums import Currency, QuoteStatus
from backend.features.woven_costing.repositories.quote_data import price_lists, quote_versions, rate_on

MAX_SHOWN = 300


class PreviewChemicalPricesService(BaseService[PriceFileRequest, PriceFilePreviewResponse]):
    def execute(self, request: PriceFileRequest) -> PriceFilePreviewResponse:
        AccessBusiness().ensure_use_case(self.current_user, "UC-72")
        MasterBusiness().ensure_file(request.file)
        business = ChemicalPriceBusiness()
        lists = price_lists()
        business.ensure_unique_date(request.effective_from, lists)
        rate = request.exchange_rate or rate_on(request.effective_from)
        if not rate:
            raise WovenFileError("Vui lòng nhập tỷ giá để đổi các đơn giá USD.")
        raw = ChemicalPriceFileReaderBuilder(request.file).build()
        rows, warnings, errors = business.rows(raw, rate)
        business.ensure_file(errors)
        current = business.effective(lists, request.effective_from)
        old = {chemical_key(r.name): r for r in (current.rows if current else [])}
        new = {chemical_key(r.name): r for r in rows}
        changes = [PriceChangeDTO(name=r.name, old_price=old[k].price_per_kg, new_price=r.price_per_kg)
                   for k, r in new.items() if k in old and old[k].price_per_kg != r.price_per_kg]  # fmt: skip
        changed_names = {chemical_key(c.name) for c in changes}
        affected = 0
        for versions in quote_versions().values():
            quote = versions[-1]
            if quote.status == QuoteStatus.APPROVED and any(
                chemical_key(line.chemical) in changed_names for layer in quote.layers for line in layer.lines
            ):
                affected += 1
        usd = sum(1 for r in rows if r.currency == Currency.USD)
        return PriceFilePreviewResponse(
            row_count=len(rows), usd_count=usd, added=len(set(new) - set(old)), removed=len(set(old) - set(new)),
            changes=changes[:MAX_SHOWN], affected_quotes=affected, warnings=warnings,
            rows=[ChemicalRowDTO(**r.model_dump()) for r in rows[:MAX_SHOWN]], exchange_rate=rate,
            message=f"File có {len(rows)} hóa chất ({usd} dòng USD), {len(changes)} hóa chất đổi giá.",
        )  # fmt: skip
