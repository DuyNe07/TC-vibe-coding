"""4.1a (2026-12-30, BR-230): the WFX and the Peace data of a fabric code, kept apart, and the source a costsheet uses."""

from decimal import Decimal

from pydantic import Field

from backend.core.base import BaseValueObject
from backend.features.woven_costing.models.enums import NO_DYEING_FORMS, NO_WEAVING_FORMS, FabricSource, SaleForm
from backend.features.woven_costing.models.fabric import Fabric

FILE_SOURCES = (FabricSource.WFX, FabricSource.PEACE)  # order of the screens: the default source first
DEFAULT_SOURCE = FabricSource.WFX  # BR-231
PLACEHOLDERS = (None, Decimal(0), Decimal(1))  # 1 = number typed for the time being in WFX
GREIGE_NEEDED = (
    ("greige_width_cm", "khổ mộc"),
    ("greige_warp_density", "mật độ dọc mộc"),
    ("greige_weft_density", "mật độ ngang mộc"),
    ("greige_g_per_m", "g/m mộc"),
)
FINISHED_NEEDED = (
    ("finished_g_per_m", "g/m thành phẩm"),
    ("finished_weft_density", "mật độ ngang thành phẩm"),
)
YARNS = "dòng sợi"


def other_source(source: FabricSource) -> FabricSource:
    return FabricSource.PEACE if source == FabricSource.WFX else FabricSource.WFX


def missing_of(fabric: Fabric, sale_form: SaleForm | None = None) -> list[str]:
    """BR-231: what the sale form needs and the data does not have (empty, 0 or 1, no yarn). Without a sale form
    everything counts."""
    needed = GREIGE_NEEDED + (() if sale_form in NO_DYEING_FORMS else FINISHED_NEEDED)
    found = [label for field, label in needed if getattr(fabric.specs, field) in PLACEHOLDERS]
    if sale_form not in NO_WEAVING_FORMS and not fabric.yarns:
        found.append(YARNS)
    return found


class FabricSourceData(Fabric):
    """4.1a one fabric code × one source (WFX / Peace) with the yarns of that source."""

    from_file: bool = False  # True once a file of this source was saved since both sources are kept apart


class FabricSet(BaseValueObject):
    """One fabric code: its 4.1 row and the data of each source.

    A code stored before 2026-12-30 has no 4.1a row: its 4.1 row stands for the source written on it."""

    base: Fabric
    sources: list[FabricSourceData] = Field(default_factory=list)
    borrowed: FabricSource | None = None  # source read from the 4.1 row, not stored apart yet

    @classmethod
    def of_rows(cls, base: Fabric, rows: list[FabricSourceData]) -> "FabricSet":
        if base.source not in FILE_SOURCES:  # "Nhập tay": only the 4.1 row counts
            return cls(base=base)
        found = {row.source: row for row in rows}
        borrowed = base.source if base.source not in found else None
        if borrowed is not None:
            values = base.model_dump(exclude={"id"})
            found[base.source] = FabricSourceData(**values)
        loss = base.specs.warping_loss_rate  # one warping loss per code (BR-230)
        ordered = [found[s] for s in FILE_SOURCES if s in found]
        return cls(base=base, borrowed=borrowed, sources=[
            row.model_copy(update={"specs": row.specs.model_copy(update={"warping_loss_rate": loss})})
            for row in ordered
        ])  # fmt: skip

    @property
    def is_manual(self) -> bool:
        return self.base.source == FabricSource.MANUAL

    @property
    def names(self) -> list[FabricSource]:
        return [row.source for row in self.sources]

    @property
    def has_both(self) -> bool:
        return len(self.sources) == len(FILE_SOURCES)

    def reminder(self, source: FabricSource, sale_form: SaleForm | None) -> str:
        """BR-233: the source in use lacks numbers the sale form needs: the other one has them all (change to it), or no
        source has them (BR-231: told, never filled in)."""
        mine = None if self.is_manual else self.of(source)
        lacking = missing_of(mine, sale_form) if mine is not None else []
        if not lacking:
            return ""
        other = other_source(source)
        theirs = self.of(other)
        text = f"{source} thiếu {', '.join(lacking)}"
        if theirs is not None and not missing_of(theirs, sale_form):
            return f'{text}, {other} có đủ. Bấm "Đổi sang {other}" nếu muốn dùng.'
        return f"{text}. Hãy nhờ Phòng SO kiểm tra mã vải trước khi dùng giá này."

    def of(self, source: FabricSource) -> Fabric | None:
        if self.is_manual:
            return self.base if source == FabricSource.MANUAL else None
        return next((row for row in self.sources if row.source == source), None)


class FabricChoice(BaseValueObject):
    """BR-231: the data a costsheet takes and why it is not the default source."""

    fabric: Fabric
    note: str = ""
