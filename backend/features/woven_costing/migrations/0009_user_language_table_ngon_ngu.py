"""User language table ("ngôn ngữ của người dùng", 4.40, extension 2026-12-09).

Revision 0009, created 2026-12-10.
- xuan2894__woven_costing__user_language: new table, one JSON document per user who chose Tiếng Việt / English.
Existing tables are not changed. Tables hold one JSON document per row: change them with
``from backend.core import migration_ops as ops``. Never import feature models here: they change later, and a revision
must keep working on the data as it was.
"""

from backend.core import migration_ops as ops

revision = "0009"
down_revision = "0008"
branch_labels = None
depends_on = None


def upgrade() -> None:
    ops.create_document_table(ops.feature_table("woven_costing", "user_language"))


def downgrade() -> None:
    raise NotImplementedError("Stored user languages are never dropped: restore a database backup instead")
