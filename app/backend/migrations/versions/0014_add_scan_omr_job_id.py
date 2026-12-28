"""add omr_job_id to scans

Revision ID: 0014
Revises: 0013
Create Date: 2026-08-04

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0014"
down_revision: str | Sequence[str] | None = "0013"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "scans",
        sa.Column("omr_job_id", sa.String(), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("scans", "omr_job_id")
