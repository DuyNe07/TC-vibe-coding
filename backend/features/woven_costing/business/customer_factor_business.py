"""BR-224 / BR-225 factors of a customer (4.7a, 2026-12-25): which table and lines a costsheet uses, checks on saving."""

from decimal import Decimal

from backend.core.base import BaseBusiness, BaseBusinessRule
from backend.features.woven_costing.business.numbers import same_text
from backend.features.woven_costing.models.checks import Check
from backend.features.woven_costing.models.costsheet import Costsheet
from backend.features.woven_costing.models.enums import FactorStage
from backend.features.woven_costing.models.master import (
    Customer,
    CustomerFactorLine,
    CustomerFactorTable,
    NamedCustomerFactors,
)


class CustomerFactorRule(BaseBusinessRule[Check]):
    """Target text = the whole message (BR-225 has one message per check)."""

    code = "BR-225"
    message = "Bảng hệ số theo khách hàng không hợp lệ."

    def is_satisfied_by(self, target: Check) -> bool:
        return target.ok

    def describe_violation(self, target: Check) -> str:
        return target.text


def _ensure(ok: bool, message: str) -> None:
    CustomerFactorRule().check(Check(ok=ok, text=message))


class CustomerFactorBusiness(BaseBusiness[Check]):
    def table_for(self, sheet: Costsheet, tables: list[NamedCustomerFactors]) -> CustomerFactorTable | None:
        """BR-224: newest active table of the customer and sale form with effective_from <= costing date."""
        found = [
            t.table
            for t in tables
            if t.table.active
            and sheet.customer_name
            and same_text(t.customer_name, sheet.customer_name)
            and sheet.sale_form in t.table.sale_forms
            and t.table.effective_from <= sheet.costing_date
        ]
        return max(found, key=lambda t: t.effective_from, default=None)

    def lines_for(
        self, table: CustomerFactorTable | None, stage: FactorStage, size_material: str, ends: Decimal
    ) -> list[CustomerFactorLine]:
        """BR-224: lines of the stage whose conditions (size material, warp ends lower than max_ends) are met."""
        if table is None:
            return []
        return [line for line in table.lines if line.stage == stage and self._met(line, size_material, ends)]

    @staticmethod
    def _met(line: CustomerFactorLine, size_material: str, ends: Decimal) -> bool:
        if line.size_materials and not any(same_text(m, size_material) for m in line.size_materials):
            return False
        return line.max_ends is None or ends < line.max_ends

    def ensure_customer(self, customer: Customer | None, stored: CustomerFactorTable | None) -> Customer:
        """BR-225: a customer of the list; one no longer used is accepted only on the table it already has."""
        same = customer is not None and stored is not None and stored.customer_id == customer.id
        _ensure(customer is not None and (customer.active or same), "Vui lòng chọn khách hàng.")
        assert customer is not None
        return customer

    def ensure_lines(self, sale_forms: int, lines: list[tuple[FactorStage, str, Decimal, list[str], int | None]],
                     size_materials: list[str]) -> None:  # fmt: skip
        """BR-225: (stage, cost item, multiplier, size materials, max ends) of every line, checked top to bottom."""
        _ensure(sale_forms > 0, "Vui lòng chọn ít nhất 1 hình thức bán.")
        _ensure(bool(lines), "Vui lòng nhập ít nhất 1 dòng hệ số.")
        seen: set[tuple[str, str]] = set()
        for n, (stage, item, multiplier, materials, max_ends) in enumerate(lines, start=1):
            _ensure((stage, item) not in seen, f"Dòng {n}: trùng {stage} – {item}.")
            seen.add((stage, item))
            _ensure(multiplier > 0, f"Dòng {n}: hệ số nhân phải lớn hơn 0.")
            _ensure(stage == FactorStage.SIZING or (not materials and max_ends is None),
                    f"Dòng {n}: nguyên liệu hồ và tổng canh chỉ dùng cho Mắc Hồ.")  # fmt: skip
            for name in materials:
                known = any(same_text(name, m) for m in size_materials)
                _ensure(known, f'Dòng {n}: nguyên liệu hồ "{name}" không có trong bảng định mức.')

    def ensure_date_free(self, wanted: CustomerFactorTable, customer: Customer,
                         tables: list[CustomerFactorTable]) -> None:  # fmt: skip
        """BR-225: one active table per customer and effective date."""
        taken = wanted.active and any(
            t.active and t.id != wanted.id and t.customer_id == customer.id
            and t.effective_from == wanted.effective_from for t in tables
        )  # fmt: skip
        _ensure(not taken,
                f"Khách {customer.name} đã có bảng hệ số hiệu lực từ {wanted.effective_from:%d/%m/%Y}.")  # fmt: skip
