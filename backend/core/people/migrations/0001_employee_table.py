"""Employees listed in the HR files (backend/core/people/directory.py).

Revision 0001 of the chain "core_people". Idempotent: nothing changes where the app already created the table on
first use (APP_DB_AUTO_CREATE).
"""

from backend.core import migration_ops as ops

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None

TABLE = "core__employee"


def upgrade() -> None:
    ops.create_document_table(TABLE)


def downgrade() -> None:
    ops.drop_table(TABLE)
