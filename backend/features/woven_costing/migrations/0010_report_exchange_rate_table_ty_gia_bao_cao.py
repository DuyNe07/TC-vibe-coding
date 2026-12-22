"""Report exchange rate table ("tỷ giá báo cáo ngành theo năm", 4.41, extension 2026-12-21).

Revision 0010, created 2026-12-21.
- xuan2894__woven_costing__report_exchange_rate: new table, one JSON document per year (VND / USD of the department
  revenue reports, BR-200). The year 2026 = 24.200 is added by the app the first time the table is read.
Existing tables are not changed (the new fields of the revenue reports have defaults inside their JSON document).
Tables hold one JSON document per row: change them with ``from backend.core import migration_ops as ops``. Never
import feature models here: they change later, and a revision must keep working on the data as it was.
"""

from backend.core import migration_ops as ops

revision = "0010"
down_revision = "0009"
branch_labels = None
depends_on = None


def upgrade() -> None:
    ops.create_document_table(ops.feature_table("woven_costing", "report_exchange_rate"))


def downgrade() -> None:
    raise NotImplementedError("Stored report exchange rates are never dropped: restore a database backup instead")
