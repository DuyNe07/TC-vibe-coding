"""4.35 (phase 2, 2026-12-03): quote request of Sales to the TCDN dyeing plant (BR-144)."""

from datetime import datetime
from decimal import Decimal

from backend.core.base import BaseEntity
from backend.features.woven_costing.models.enums import (
    QuoteKind,
    QuoteRequestKind,
    QuoteRequestStatus,
    ReviewDocType,
)

TARGET_EXTRA_COST = "Chi phí phát sinh"


class QuoteRequest(BaseEntity):
    """4.35 one request. ``target`` = line of the document that needs the price (stage name, feature name, special dye
    or "Chi phí phát sinh"), ``target_index`` = its position, ``quote_kind`` = kind of chemical quote expected."""

    request_no: str
    kind: QuoteRequestKind
    doc_type: ReviewDocType = ReviewDocType.COSTSHEET
    doc_id: str = ""
    doc_no: str = ""
    version: int = 1
    line_no: int | None = None
    target: str = ""
    target_index: int | None = None
    quote_kind: QuoteKind | None = None
    tcfno: str = ""
    sy_item: str = ""
    customer_name: str = ""
    treatment: str = ""
    process: str = ""
    color: str = ""
    quantity_m: Decimal | None = None
    sales_note: str = ""
    status: QuoteRequestStatus = QuoteRequestStatus.NEW
    assignee: str = ""
    assignee_name: str = ""
    answer_code: str = ""
    reject_reason: str = ""
    created_by: str = ""
    created_by_name: str = ""
    answered_at: datetime | None = None
    applied: bool = False  # the price was written into the document (BR-144)
