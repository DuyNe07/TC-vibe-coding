"""Dyeing process reference tables ("quy trình ngành", 4.25 / 4.26, extension 2026-11-30).

Revision 0002, created 2026-12-01.
- xuan2894__woven_costing__process_ref_upload: new table, one JSON document per saved F-10 file.
- xuan2894__woven_costing__process_ref_row: new table, one JSON document per row of a saved file.
Tables hold one JSON document per row: change them with ``from backend.core import migration_ops as ops``. Never
import feature models here: they change later, and a revision must keep working on the data as it was.
"""

from backend.core import migration_ops as ops

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    ops.create_document_table(ops.feature_table("woven_costing", "process_ref_upload"))
    ops.create_document_table(ops.feature_table("woven_costing", "process_ref_row"))


def downgrade() -> None:
    raise NotImplementedError("Stored process references are never dropped: restore a database backup instead")
