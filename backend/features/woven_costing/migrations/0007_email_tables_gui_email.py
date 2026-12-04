"""E-mail tables ("email", 4.36..4.38, extension 2026-12-03).

Revision 0007, created 2026-12-04.
- xuan2894__woven_costing__recipient_email: new table, the e-mail address of one user of the app (4.36).
- xuan2894__woven_costing__email_preference: new table, one e-mail type a user switched off (4.37).
- xuan2894__woven_costing__email_log: new table, one row per e-mail the app sent or tried to send (4.38).
Existing tables are not changed.
Never import feature models here: they change later, and a revision must keep working on the data as it was.
"""

from backend.core import migration_ops as ops

revision = "0007"
down_revision = "0006"
branch_labels = None
depends_on = None

TABLES = ("recipient_email", "email_preference", "email_log")


def upgrade() -> None:
    for name in TABLES:
        ops.create_document_table(ops.feature_table("woven_costing", name))


def downgrade() -> None:
    raise NotImplementedError("Stored e-mail rows are never dropped: restore a database backup instead")
