"""Revenue report table ("báo cáo doanh thu ngành", 4.30, extension 2026-12-02).

Revision 0004, created 2026-12-02.
- xuan2894__woven_costing__revenue_report: new table, one JSON document per department x month (lines inside).
Existing tables are not changed. Tables hold one JSON document per row: change them with
``from backend.core import migration_ops as ops``. Never import feature models here: they change later, and a revision
must keep working on the data as it was.
"""

from backend.core import migration_ops as ops

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None


def upgrade() -> None:
    ops.create_document_table(ops.feature_table("woven_costing", "revenue_report"))


def downgrade() -> None:
    raise NotImplementedError("Stored revenue reports are never dropped: restore a database backup instead")
