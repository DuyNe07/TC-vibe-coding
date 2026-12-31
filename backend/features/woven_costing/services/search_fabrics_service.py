"""UC-04 Tra cứu mã vải."""

from decimal import Decimal

from backend.core.base import BaseService, stamp_of
from backend.features.woven_costing.builders.dto_builders import FabricDetailBuilder, FabricRowsBuilder
from backend.features.woven_costing.builders.fabric_compare_builder import spec_rows, yarn_rows
from backend.features.woven_costing.business.fabric_source_business import FabricSourceBusiness
from backend.features.woven_costing.dto.fabric_dto import (
    SearchFabricsRequest,
    SearchFabricsResponse,
    StandardHistoryDTO,
)
from backend.features.woven_costing.models.enums import FabricSource, StandardStatus
from backend.features.woven_costing.models.fabric_source import FILE_SOURCES, FabricSet, missing_of
from backend.features.woven_costing.models.standard_source import standard_of, yarns_differ
from backend.features.woven_costing.repositories.fabric_repository import FabricSourceRepository, load_fabric_sets
from backend.features.woven_costing.repositories.standard_repository import (
    StandardSourceRepository,
    YarnNameRepository,
)


class SearchFabricsService(BaseService[SearchFabricsRequest, SearchFabricsResponse]):
    def execute(self, request: SearchFabricsRequest) -> SearchFabricsResponse:
        """2026-12-30 (BR-230): one row per code with the numbers of the source a new costsheet takes (BR-231)."""
        business = FabricSourceBusiness()
        keyword = request.keyword.strip().casefold()
        stored = load_fabric_sets()
        names, choices = YarnNameRepository().names(), StandardSourceRepository().latest()
        standards = {code: standard_of(f, choices.get(code), names) for code, f in stored.items() if not f.is_manual}
        shown = {code: business.choose(f, standard=standards.get(code)).fabric for code, f in sorted(stored.items())}
        fabrics = [
            f
            for code, f in shown.items()
            if (not keyword or keyword in f"{f.tcfno} {f.fabric_name}".casefold())
            and (request.source is None or stored[code].of(request.source) is not None)
            and (not request.missing_yarn_only or not f.yarns)
            and (not request.both_sources_only or stored[code].has_both)
            and (not request.wfx_missing_only or self._wfx_missing(stored[code]))
            and (not request.different_yarns_only or yarns_differ(stored[code], names))
            and (request.standard_status is None
                 or (code in standards and standards[code].status == request.standard_status))
        ]  # fmt: skip
        if request.standard_status is not None:  # UC-118: the biggest differences first
            fabrics.sort(key=lambda f: standards[f.tcfno].gap_pct or Decimal(-1), reverse=True)
        details = []
        selected = stored.get((request.selected_tcfno or "").strip().upper())
        if selected is not None:
            stamp = stamp_of([selected.base, *FabricSourceRepository().of_code(selected.base.tcfno)])
            rows = selected.sources or [selected.base]
            details = [FabricDetailBuilder(f, stamp).build() for f in rows]
        first = shown[selected.base.tcfno].source if selected is not None else None
        self.logger.info("UC-04 keyword=%r source=%s -> %s fabrics", request.keyword, request.source, len(fabrics))
        return SearchFabricsResponse(
            total=len(fabrics),
            rows=FabricRowsBuilder(
                fabrics, {code: " + ".join(f.names) or str(f.base.source) for code, f in stored.items()}, standards
            ).build(),
            open_count=sum(1 for s in standards.values() if s.status == StandardStatus.OPEN),
            standard_history=[
                StandardHistoryDTO(source=c.source, decided_by_name=c.decided_by_name, decided_at=c.created_at,
                                   reason=c.reason)
                for c in (StandardSourceRepository().history(selected.base.tcfno) if selected is not None else [])
            ],  # fmt: skip
            detail=next((d for d in details if d.source == first), None),
            details=details,
            source_specs=spec_rows(*selected.sources) if selected is not None and selected.has_both else [],
            source_yarns=yarn_rows(*selected.sources) if selected is not None and selected.has_both else [],
            not_loaded=[s for s in FILE_SOURCES
                        if not any(row.source == s and row.from_file for f in stored.values() for row in f.sources)],
        )  # fmt: skip

    def _wfx_missing(self, fabrics: FabricSet) -> bool:
        wfx = None if fabrics.is_manual else fabrics.of(FabricSource.WFX)
        return wfx is not None and bool(missing_of(wfx))
