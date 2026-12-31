"""UC-114 (2026-12-30): both sources of a fabric code side by side, results before / after the change (BR-232)."""

from decimal import Decimal

from backend.core.base import BaseBuilder
from backend.features.woven_costing.dto.costsheet_dto import (
    FabricSourceCompareResponse,
    SourceResultDTO,
)
from backend.features.woven_costing.dto.fabric_dto import SourceSpecRowDTO, SourceYarnRowDTO
from backend.features.woven_costing.models.costsheet import Costsheet
from backend.features.woven_costing.models.enums import FabricSource, YarnDirection
from backend.features.woven_costing.models.fabric import Fabric, FabricYarn
from backend.features.woven_costing.models.fabric_source import FabricSet, missing_of

SPEC_LABELS = (
    ("Khổ mộc (cm)", "greige_width_cm"),
    ("Mật độ dọc mộc", "greige_warp_density"),
    ("Mật độ ngang mộc", "greige_weft_density"),
    ("g/m2 mộc", "greige_gsm"),
    ("g/m mộc", "greige_g_per_m"),
    ("Khổ thành phẩm (cm)", "finished_width_cm"),
    ("Mật độ dọc thành phẩm", "finished_warp_density"),
    ("Mật độ ngang thành phẩm", "finished_weft_density"),
    ("g/m2 thành phẩm", "finished_gsm"),
    ("g/m thành phẩm", "finished_g_per_m"),
)


def spec_rows(wfx: Fabric, peace: Fabric) -> list[SourceSpecRowDTO]:
    rows = []
    for label, field in SPEC_LABELS:
        a, b = getattr(wfx.specs, field), getattr(peace.specs, field)
        rows.append(SourceSpecRowDTO(label=label, wfx=a, peace=b, different=a != b))
    return rows


def yarn_rows(wfx: Fabric, peace: Fabric) -> list[SourceYarnRowDTO]:
    rows = []
    for direction in (YarnDirection.WARP, YarnDirection.WEFT):
        left = [y for y in wfx.yarns if y.direction == direction]
        right = [y for y in peace.yarns if y.direction == direction]
        for i in range(max(len(left), len(right))):
            a, b = (left[i] if i < len(left) else None), (right[i] if i < len(right) else None)
            rows.append(
                SourceYarnRowDTO(
                    direction=direction, seq=i + 1, wfx=_name(a), wfx_ratio=a.ratio if a else None, peace=_name(b),
                    peace_ratio=b.ratio if b else None,
                    different=(_name(a), a.ratio if a else None) != (_name(b), b.ratio if b else None),
                )
            )  # fmt: skip
    return rows


def _name(yarn: FabricYarn | None) -> str:
    return (yarn.raw_yarn_name or yarn.yarn_name) if yarn is not None else ""


class FabricCompareBuilder(BaseBuilder[FabricSourceCompareResponse]):
    def __init__(
        self, fabrics: FabricSet, before: Costsheet, after: Costsheet, unpriced: tuple[list[str], list[str]]
    ) -> None:
        self.fabrics = fabrics
        self.before, self.after = before, after
        self.unpriced = unpriced  # yarn names without price before / after

    def result(self, sheet: Costsheet, unpriced: list[str]) -> SourceResultDTO:
        r = sheet.result
        fabric = self.fabrics.of(sheet.fabric_source)
        missing = missing_of(fabric, sheet.sale_form) if fabric is not None else []
        return SourceResultDTO(source=sheet.fabric_source, shrinkage=r.shrinkage or Decimal(0),
                               unit_cost_vnd=r.unit_cost_vnd, gp_pct=r.gp_pct, unpriced=unpriced,
                               missing=missing)  # fmt: skip

    def build(self) -> FabricSourceCompareResponse:
        wfx, peace = self.fabrics.of(FabricSource.WFX), self.fabrics.of(FabricSource.PEACE)
        both = wfx is not None and peace is not None
        return FabricSourceCompareResponse(
            tcfno=self.fabrics.base.tcfno,
            specs=spec_rows(wfx, peace) if both else [],
            yarns=yarn_rows(wfx, peace) if both else [],
            before=self.result(self.before, self.unpriced[0]),
            after=self.result(self.after, self.unpriced[1]),
        )
