"""UC-30 rows of "Việc chờ tôi" (2026-11-27: the "Chờ tôi duyệt" columns that let a leader approve from outside)."""

from datetime import datetime
from decimal import Decimal

from backend.core.base import BaseBuilder
from backend.features.woven_costing.builders.demand_chain_builder import DemandChainBuilder
from backend.features.woven_costing.builders.dyeing_job_builders import revenue_per_m_usd
from backend.features.woven_costing.dto.list_dto import TaskRowDTO
from backend.features.woven_costing.models.approval import ApprovalItem
from backend.features.woven_costing.models.costsheet import Costsheet
from backend.features.woven_costing.models.dyeing_job import DyeingJob

ZERO = Decimal(0)
CHAIN_COSTS = {"Chi phí Sợi": "yarn_per_m", "Chi phí Dệt": "weaving_per_m", "Chi phí Nhuộm": "dyeing_per_m"}


def _text(value: object) -> str | None:
    return str(value) if value is not None else None


class TaskRowBuilder(BaseBuilder[TaskRowDTO]):
    """A costsheet row; the full approval columns only when ``detail`` (group "Chờ tôi duyệt")."""

    def __init__(self, sheet: Costsheet, reason: str = "", *, detail: bool = False, attention: str = "",
                 previous: Costsheet | None = None, submitted_at: datetime | None = None) -> None:  # fmt: skip
        self.sheet = sheet
        self.reason = reason
        self.detail = detail
        self.attention = attention
        self.previous = previous
        self.submitted_at = submitted_at

    def build(self) -> TaskRowDTO:
        s, r = self.sheet, self.sheet.result
        row = TaskRowDTO(
            costsheet_id=s.id, costsheet_no=s.costsheet_no, version=s.version, customer_name=s.customer_name,
            tcfno=s.tcfno, sales_name=s.sales_name, costing_date=s.costing_date, gp_pct=r.gp_pct, op_pct=r.op_pct,
            reason=self.reason or None,
        )  # fmt: skip
        if not self.detail:
            return row
        price = s.price
        costs = {
            CHAIN_COSTS[step.step]: step.cost_per_m
            for step in DemandChainBuilder(s).build()
            if step.step in CHAIN_COSTS
        }
        prev = self.previous
        return row.model_copy(
            update={
                "team": s.team,
                "fabric_name": s.fabric_snapshot.fabric_name,
                "market": _text(s.market),
                "dye_plant": _text(s.dye_plant),
                "sale_form": _text(s.sale_form),
                "order_type": _text(s.order_type),
                "price_type": _text(s.price_type),
                "order_meters": s.order_meters,
                "submitted_at": self.submitted_at,
                "delivery_date": s.delivery_date,
                "sell_price": price.sell_price_input,
                "sell_currency": _text(price.sell_price_currency),
                "cogs_vnd": r.cogs_vnd if r.calculated else None,
                "gp_vnd": r.gp if r.calculated else None,
                "price_with_vat": r.price_with_vat if r.calculated else None,
                **costs,
                "shrinkage": r.shrinkage if r.calculated else None,
                "prev_sell_price": prev.price.sell_price_input if prev else None,
                "prev_gp_pct": prev.result.gp_pct if prev else None,
                "attention": self.attention,
                "gp_below": r.gp_below,
                "op_below": r.op_below,
                "note": s.note or None,
                "oc_no": s.oc_no or None,
                "oc_nos": [s.oc_no] if s.oc_no else [],
                "item_names": [n for n in (s.tcfno, s.fabric_snapshot.fabric_name) if n],
                "exchange_rate": s.exchange_rate,
                "sell_vnd": r.sell_price_vnd if r.calculated else None,
                "sell_usd": r.sell_price_vnd / s.exchange_rate if r.calculated and s.exchange_rate else None,
                "op_vnd": r.op if r.calculated else None,
                "gp_threshold": r.gp_threshold,
            }
        )


class JobTaskRowBuilder(BaseBuilder[TaskRowDTO]):
    """A dyeing job order row (2026-11-25); 2026-11-27 + contract, plant, totals and "Cần chú ý"."""

    def __init__(self, job: DyeingJob, reason: str = "", attention: str = "") -> None:
        self.job = job
        self.reason = reason
        self.attention = attention

    def build(self) -> TaskRowDTO:
        j, r = self.job, self.job.result
        oc_nos = list(dict.fromkeys(line.oc_no for line in j.lines if line.oc_no))
        names = list(dict.fromkeys(line.item_code for line in j.lines if line.item_code))
        per_m = r.calculated and r.total_quantity > 0
        return TaskRowDTO(
            costsheet_id=j.id, costsheet_no=j.job_no, customer_name=j.customer_name, sales_name=j.sales_name,
            costing_date=j.costing_date, gp_pct=r.gp_pct, reason=self.reason or None, contract_no=j.contract_no or None,
            dye_plant=_text(j.dye_plant), total_quantity=r.total_quantity if r.calculated else None,
            total_revenue=r.total_revenue if r.calculated else None, attention=self.attention, gp_below=r.gp_below,
            team=j.team, oc_no=", ".join(oc_nos) or None, fabric_name=", ".join(names) or None, oc_nos=oc_nos,
            item_names=names, order_meters=r.total_quantity if r.calculated else None, exchange_rate=j.exchange_rate,
            sell_vnd=r.total_revenue / r.total_quantity if per_m else None, sell_usd=revenue_per_m_usd(j),
            gp_vnd=r.gp / r.total_quantity if per_m else None, gp_threshold=r.gp_threshold,
        )  # fmt: skip


class ApprovalItemBuilder(BaseBuilder[ApprovalItem]):
    """2026-12-24: a row of an approval table -> what BR-218 / BR-219 work on."""

    def __init__(self, row: TaskRowDTO) -> None:
        self.row = row

    def build(self) -> ApprovalItem:
        r = self.row
        return ApprovalItem(
            id=r.costsheet_id or "", label=f"{r.costsheet_no} v{r.version}" if r.version else r.costsheet_no or "",
            sales=r.sales_name or "", team=r.team or "", oc_nos=r.oc_nos, names=r.item_names, meters=r.order_meters,
            rate=r.exchange_rate, sell=r.sell_vnd, cogs=r.cogs_vnd, gp=r.gp_vnd, op=r.op_vnd,
        )  # fmt: skip
