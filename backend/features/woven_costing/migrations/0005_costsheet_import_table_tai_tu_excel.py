"""Costsheet import table ("costsheet tải từ file Excel", 4.31, extension 2026-12-02).

Revision 0005, created 2026-12-02.
- xuan2894__woven_costing__costsheet_import: new table, one JSON document per costsheet created from a file (comparison
  rows and anomalies inside).
Existing tables are not changed. Tables hold one JSON document per row: change them with
``from backend.core import migration_ops as ops``. Never import feature models here: they change later, and a revision
must keep working on the data as it was.
"""

from backend.core import migration_ops as ops

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None


def upgrade() -> None:
    ops.create_document_table(ops.feature_table("woven_costing", "costsheet_import"))


def downgrade() -> None:
    raise NotImplementedError("Stored costsheet imports are never dropped: restore a database backup instead")
