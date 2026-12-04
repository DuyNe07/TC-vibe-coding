"""Quote tables of the TCDN dyeing plant ("báo giá ngành Nhuộm TCDN", phase 2, 4.32..4.35, extension 2026-12-03).

Revision 0006, created 2026-12-03.
- xuan2894__woven_costing__chemical_price_list: new table, one JSON document per chemical price list (4.32).
- xuan2894__woven_costing__chemical_quote: new table, one JSON document per version of a chemical quote code (4.33).
- xuan2894__woven_costing__sy_memory: new table, SY name chosen for a fabric code (BR-142).
- xuan2894__woven_costing__item_quote: new table, one JSON document per version of an item quote (4.34).
- xuan2894__woven_costing__quote_request: new table, one JSON document per quote request (4.35).
Existing tables are not changed: the new fields of costsheets / dyeing job orders have defaults (empty = typed price).
Never import feature models here: they change later, and a revision must keep working on the data as it was.
"""

from backend.core import migration_ops as ops

revision = "0006"
down_revision = "0005"
branch_labels = None
depends_on = None

TABLES = ("chemical_price_list", "chemical_quote", "sy_memory", "item_quote", "quote_request")


def upgrade() -> None:
    for name in TABLES:
        ops.create_document_table(ops.feature_table("woven_costing", name))


def downgrade() -> None:
    raise NotImplementedError("Stored quotes are never dropped: restore a database backup instead")
