"""2026-12-24 approval tables of "Việc chờ tôi": BR-218 filters, BR-219 averages of the ticked rows."""

from collections.abc import Sequence
from decimal import Decimal

from backend.core.base import BaseBusiness
from backend.features.woven_costing.business.numbers import ZERO, div, num
from backend.features.woven_costing.models.approval import ApprovalFilter, ApprovalItem, GroupAverage


def _contains(texts: Sequence[str], typed: str) -> bool:
    wanted = typed.strip().casefold()
    return not wanted or any(wanted in text.casefold() for text in texts)


class ApprovalTableBusiness(BaseBusiness[ApprovalItem]):
    # ---- BR-218 --------------------------------------------------------------------------------------------------
    def matches(self, item: ApprovalItem, wanted: ApprovalFilter) -> bool:
        return (
            (not wanted.sales or item.sales in wanted.sales)
            and (not wanted.teams or item.team in wanted.teams)
            and _contains(item.oc_nos, wanted.oc_no)
            and _contains(item.names, wanted.name)
        )

    # ---- BR-219 --------------------------------------------------------------------------------------------------
    def average(self, items: Sequence[ApprovalItem]) -> GroupAverage:
        """Each row is turned into USD at its own rate, then weighted by its metres."""
        usable = [i for i in items if i.gp is not None and i.sell is not None and num(i.meters) > 0 and num(i.rate) > 0]
        left_out = [i.label for i in items if i not in usable]
        meters = sum((num(i.meters) for i in usable), ZERO)

        def total(field: str) -> Decimal:
            return sum((num(getattr(i, field)) / num(i.rate) * num(i.meters) for i in usable), ZERO)

        sell, cogs, gp, op = total("sell"), total("cogs"), total("gp"), total("op")
        return GroupAverage(
            count=len(items), meters=meters, sell=div(sell, meters), cogs=div(cogs, meters), gp=div(gp, meters),
            gp_pct=div(gp, sell), op=div(op, meters), op_pct=div(op, sell), left_out=left_out,
        )  # fmt: skip

    def left_out_text(self, average: GroupAverage) -> str:
        if not average.left_out:
            return ""
        return f"{len(average.left_out)} phiếu chưa đủ số để tính trung bình: {', '.join(average.left_out)}."
