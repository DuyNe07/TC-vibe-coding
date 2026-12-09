"""Dyeing job import table ("phiếu gia công tải từ file Excel", 4.39, extension 2026-12-08).

Revision 0008, created 2026-12-08.
- xuan2894__woven_costing__dyeing_job_import: new table, one JSON document per dyeing job order created from a file
  (comparison rows and anomalies inside).
Existing tables are not changed. Tables hold one JSON document per row: change them with
``from backend.core import migration_ops as ops``. Never import feature models here: they change later, and a revision
must keep working on the data as it was.
"""

from backend.core import migration_ops as ops

revision = "0008"
down_revision = "0007"
branch_labels = None
depends_on = None


def upgrade() -> None:
    ops.create_document_table(ops.feature_table("woven_costing", "dyeing_job_import"))


def downgrade() -> None:
    raise NotImplementedError("Stored dyeing job imports are never dropped: restore a database backup instead")
