"""WFX and Peace data of a fabric code kept apart ("thông số mã vải theo nguồn", 4.1a, extension 2026-12-30).

Revision 0013, created 2026-12-30.
- xuan2894__woven_costing__fabric_source: new table, one JSON document per fabric code × source (BR-230). It starts
  empty: a code without a document keeps its row of xuan2894__woven_costing__fabric, read as the data of the source
  written on that row. The documents are written when the Peace / WFX files are loaded or a fabric is edited.
Existing tables are not changed: the version running during the update reads and writes them as before.
Tables hold one JSON document per row: change them with ``from backend.core import migration_ops as ops``. Never
import feature models here: they change later, and a revision must keep working on the data as it was.
"""

from backend.core import migration_ops as ops

revision = "0013"
down_revision = "0012"
branch_labels = None
depends_on = None


def upgrade() -> None:
    ops.create_document_table(ops.feature_table("woven_costing", "fabric_source"))


def downgrade() -> None:
    raise NotImplementedError("Stored fabric data is never dropped: restore a database backup instead")
