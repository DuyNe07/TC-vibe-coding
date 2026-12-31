"""Standard source of a fabric code (4.44) and yarn names that are one yarn (4.43), extension 2026-12-30 (b), (c).

Revision 0014, created 2026-12-30.
- xuan2894__woven_costing__standard_source: new table, one JSON document per decision of SO / PD (BR-240). Empty: every
  code follows the rules of BR-239 until somebody decides.
- xuan2894__woven_costing__yarn_name: new table, one JSON document per pair of names (BR-235). Empty.
Existing tables are not changed: the items to adjust (4.45) are a new optional field inside the costsheet document.
Tables hold one JSON document per row: change them with ``from backend.core import migration_ops as ops``. Never
import feature models here: they change later, and a revision must keep working on the data as it was.
"""

from backend.core import migration_ops as ops

revision = "0014"
down_revision = "0013"
branch_labels = None
depends_on = None


def upgrade() -> None:
    ops.create_document_table(ops.feature_table("woven_costing", "standard_source"))
    ops.create_document_table(ops.feature_table("woven_costing", "yarn_name"))


def downgrade() -> None:
    raise NotImplementedError("Stored decisions are never dropped: restore a database backup instead")
