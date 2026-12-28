"""Customer factor table ("hệ số theo khách hàng", 4.7a, extension 2026-12-25).

Revision 0011, created 2026-12-25.
- xuan2894__woven_costing__customer_factor_table: new table, one JSON document per factor table of a customer
  (BR-224, BR-225). It starts empty: Phòng SO types the factors.
Existing tables are not changed (the new field of the costsheet results has a default inside its JSON document).
Tables hold one JSON document per row: change them with ``from backend.core import migration_ops as ops``. Never
import feature models here: they change later, and a revision must keep working on the data as it was.
"""

from backend.core import migration_ops as ops

revision = "0011"
down_revision = "0010"
branch_labels = None
depends_on = None


def upgrade() -> None:
    ops.create_document_table(ops.feature_table("woven_costing", "customer_factor_table"))


def downgrade() -> None:
    raise NotImplementedError("Stored customer factors are never dropped: restore a database backup instead")
