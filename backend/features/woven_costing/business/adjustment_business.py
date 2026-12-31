"""BR-243 (2026-12-30): the items a sales file left on its draft costsheet (4.45) and how they are closed."""

from collections.abc import Sequence
from typing import Any

from backend.core.base import BaseBusiness, BaseBusinessRule, utc_now
from backend.features.woven_costing.models.adjustment import YARN_KINDS, AdjustItem
from backend.features.woven_costing.models.checks import Check
from backend.features.woven_costing.models.costsheet import Costsheet
from backend.features.woven_costing.models.costsheet_input import YarnLine
from backend.features.woven_costing.models.enums import NO_WEAVING_FORMS, AdjustAction, AdjustKind, Currency, SaleForm
from backend.features.woven_costing.models.yarn_names import yarn_key

K = AdjustKind
# cells whose value on the costsheet tells that sales typed it: (block, field)
CELL_FIELDS = {
    "G70": ("weaving", "size_material"),
    "D88": ("hcm_dyeing", "dye_material"),
    "F88": ("hcm_dyeing", "color_level"),
    "D86": ("tcdn_dyeing", "dye_material"),
    "G86": ("tcdn_dyeing", "color_level"),
    "D87": ("tcdn_dyeing", "special_dye"),
    "E91": ("tcdn_dyeing", "wr_chemical"),
}


class AdjustActionRule(BaseBusinessRule[Check]):
    """Target text = the sentence shown."""

    code = "BR-243"
    message = "Mục này không xử lý được theo cách đã chọn."

    def is_satisfied_by(self, target: Check) -> bool:
        return target.ok

    def describe_violation(self, target: Check) -> str:
        return target.text or self.message


class AdjustmentBusiness(BaseBusiness[Check]):
    def rules(self) -> Sequence[BaseBusinessRule[Check]]:
        return (AdjustActionRule(),)

    def refresh(self, sheet: Costsheet, *, fabric_known: bool = True) -> Costsheet:
        """Items that answered themselves: a price typed, a cell filled in, the fabric code entered by SO / PD, a sale
        form that does not use the yarns."""
        if not sheet.to_adjust:
            return sheet
        items = [i if i.done else self._closed(i, self._answered(i, sheet, fabric_known)) for i in sheet.adjustments]
        return sheet if items == sheet.adjustments else sheet.model_copy(update={"adjustments": items})

    def _answered(self, item: AdjustItem, sheet: Costsheet, fabric_known: bool) -> str:
        if item.kind == K.NEW_FABRIC:
            if item.in_file != sheet.tcfno:
                return "Đã đổi mã vải"
            return "Mã vải đã có trong app" if fabric_known else ""
        if item.kind in YARN_KINDS and sheet.sale_form in NO_WEAVING_FORMS:
            return "Hình thức bán không dùng dòng sợi"
        if item.kind in (K.MISSING_YARN, K.NO_PRICE):
            line = self.line_of(sheet, item)
            if line is None:
                return "Sợi không còn trên phiếu"
            if line.price_input:
                return "Đã nhập giá"
            if item.kind == K.NO_PRICE and sheet.sale_form == SaleForm.WEAVING_JOB:
                return "Gia công dệt không cần giá sợi"
        if item.kind == K.NOT_IN_LIST and item.cell in CELL_FIELDS:
            block, field = CELL_FIELDS[item.cell]
            return "Đã chọn trên phiếu" if getattr(getattr(sheet, block), field) else ""
        return ""

    @staticmethod
    def file_currency(sheet: Costsheet, lines: list[YarnLine]) -> list[YarnLine]:
        """BR-242 (2026-12-31): new yarns of a costsheet made from a file (code entered by SO / PD, other source) wait
        for a price in VND, the currency of the file; a line sales already have keeps theirs."""
        if not sheet.adjustments:
            return lines
        known = {(x.direction, yarn_key(x.yarn_name)) for x in sheet.yarn_lines}
        return [
            x if x.price_input or (x.direction, yarn_key(x.yarn_name)) in known
            else x.model_copy(update={"price_currency": Currency.VND})
            for x in lines
        ]  # fmt: skip

    @staticmethod
    def _closed(item: AdjustItem, action: str, by: str = "") -> AdjustItem:
        if not action:
            return item
        return item.model_copy(update={"done": True, "action": action, "done_by": by, "done_at": utc_now()})

    @staticmethod
    def line_of(sheet: Costsheet, item: AdjustItem) -> YarnLine | None:
        key = yarn_key(item.yarn_name)
        return next((x for x in sheet.yarn_lines if x.direction == item.direction and yarn_key(x.yarn_name) == key),
                    None)  # fmt: skip

    def apply(self, sheet: Costsheet, item_id: str, action: AdjustAction, seq: int | None, by: str) -> Costsheet:
        """UC-119: one item; the caller calculates again."""
        rule = AdjustActionRule()
        item = next((i for i in sheet.to_adjust if i.id == item_id), None)
        rule.check(Check(ok=item is not None, text="Mục này vừa được xử lý. Vui lòng mở lại phiếu."))
        assert item is not None  # guarded by the rule above
        if action == AdjustAction.USE:
            return self._use(sheet, item, seq, by)
        job = sheet.sale_form == SaleForm.WEAVING_JOB
        waits = item.kind == K.NO_PRICE or (item.kind == K.MISSING_YARN and not job)
        rule.check(Check(ok=not waits, text=f"Hãy nhập giá cho sợi {item.yarn_name} ở thẻ Sợi."))
        rule.check(Check(ok=item.kind != K.NEW_FABRIC,
                         text=f"Nhờ SO / PD nhập mã {item.in_file} ở trang Dữ liệu mã vải."))  # fmt: skip
        done = "Bỏ" if item.kind == K.FILE_YARN else str(AdjustAction.DONE)
        return self._replace(sheet, {item.id: self._closed(item, done, by)})

    def _use(self, sheet: Costsheet, item: AdjustItem, seq: int | None, by: str) -> Costsheet:
        """The numbers of a yarn of the file go to a line of the costsheet (a weaving job only confirms the yarn)."""
        line = next((x for x in sheet.yarn_lines if x.direction == item.direction and x.seq == seq), None)
        AdjustActionRule().check(Check(ok=item.kind == K.FILE_YARN and line is not None,
                                       text="Vui lòng chọn dòng sợi cùng hướng của phiếu."))  # fmt: skip
        assert line is not None  # guarded by the rule above
        changes = {item.id: self._closed(item, f"Dùng cho sợi {line.yarn_name}", by)}
        if sheet.sale_form == SaleForm.WEAVING_JOB:
            for other in sheet.to_adjust:
                if other.kind == K.MISSING_YARN and self.line_of(sheet, other) == line:
                    changes[other.id] = self._closed(other, f"Trong file là {item.in_file}", by)
            return self._replace(sheet, changes)
        update: dict[str, Any] = {"tax_rate": item.tax_rate or 0, "waste_rate": item.waste_rate or 0}
        if item.price:
            update |= {"price_currency": Currency.VND, "price_input": item.price,
                       "price_entered_on": sheet.costing_date}  # fmt: skip
        lines = [x.model_copy(update=update) if x is line else x for x in sheet.yarn_lines]
        return self._replace(sheet.model_copy(update={"yarn_lines": lines}), changes)

    @staticmethod
    def _replace(sheet: Costsheet, changes: dict[str, AdjustItem]) -> Costsheet:
        return sheet.model_copy(update={"adjustments": [changes.get(i.id, i) for i in sheet.adjustments]})
