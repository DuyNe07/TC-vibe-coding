"""Scheduled jobs: who switched a job on, and every run (backend/core/jobs/store.py).

Revision 0001 of the chain "core_jobs". Idempotent: nothing changes where the app already created the tables on
first use (APP_DB_AUTO_CREATE).
"""

from backend.core import migration_ops as ops

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None

TABLES = ("core__job_switch", "core__job_run")


def upgrade() -> None:
    for name in TABLES:
        ops.create_document_table(name)


def downgrade() -> None:
    for name in TABLES:
        ops.drop_table(name)
