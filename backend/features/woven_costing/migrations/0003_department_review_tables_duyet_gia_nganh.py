"""Department review tables ("duyệt giá ngành", 4.27..4.29, extension 2026-12-02).

Revision 0003, created 2026-12-02.
- xuan2894__woven_costing__department_review: new table, one JSON document per check of a department (4.27).
- xuan2894__woven_costing__sales_request: new table, one JSON document per request to a sales person (4.28).
- xuan2894__woven_costing__department_oc_upload: new table, one JSON document per saved OC file with its rows (4.29).
Existing tables are not changed. Tables hold one JSON document per row: change them with
``from backend.core import migration_ops as ops``. Never import feature models here: they change later, and a revision
must keep working on the data as it was.
"""

from backend.core import migration_ops as ops

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    ops.create_document_table(ops.feature_table("woven_costing", "department_review"))
    ops.create_document_table(ops.feature_table("woven_costing", "sales_request"))
    ops.create_document_table(ops.feature_table("woven_costing", "department_oc_upload"))


def downgrade() -> None:
    raise NotImplementedError("Stored department reviews are never dropped: restore a database backup instead")
