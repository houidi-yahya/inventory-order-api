"""add valid_status check

Revision ID: 7bd890d68ed4
Revises: b045d179edf3
Create Date: 2026-12-19 16:26:17.003320

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '7bd890d68ed4'
down_revision: Union[str, Sequence[str], None] = 'b045d179edf3'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

def upgrade() -> None:
    op.create_check_constraint(
        "valid_status",
        "orders",
        "status in ('cart','ordered','done','cancelled')",
    )


def downgrade() -> None:
    op.drop_constraint("valid_status", "orders", type_="check")