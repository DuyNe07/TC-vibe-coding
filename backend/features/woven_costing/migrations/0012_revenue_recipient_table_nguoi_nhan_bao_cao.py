"""Recipients of the revenue report e-mail per department ("người nhận báo cáo doanh thu", 4.42, extension 2026-12-28).

Revision 0012, created 2026-12-28.
- xuan2894__woven_costing__revenue_recipient: new table, one JSON document per department (BR-226). It starts empty:
  a department without a document keeps the recipients by role.
- xuan2894__woven_costing__customer_factor: the table the customer factors (4.7a) are really stored in; revision 0011
  prepared it under another name. Created only when it does not exist yet, stored rows are not touched.
Existing tables are not changed.
Tables hold one JSON document per row: change them with ``from backend.core import migration_ops as ops``. Never
import feature models here: they change later, and a revision must keep working on the data as it was.
"""

from backend.core import migration_ops as ops

revision = "0012"
down_revision = "0011"
branch_labels = None
depends_on = None


def upgrade() -> None:
    for name in ("revenue_recipient", "customer_factor"):
        ops.create_document_table(ops.feature_table("woven_costing", name))


def downgrade() -> None:
    raise NotImplementedError("Stored recipients are never dropped: restore a database backup instead")
