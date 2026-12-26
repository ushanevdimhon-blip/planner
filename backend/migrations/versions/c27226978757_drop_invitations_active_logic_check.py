"""drop invitations active_logic check

Revision ID: c27226978757
Revises: 29b873cba93c
Create Date: 2026-12-26 18:08:25.399517

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'c27226978757'
down_revision: Union[str, Sequence[str], None] = '29b873cba93c'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.drop_constraint(
        op.f("ck_invitations_ck_invitations_active_logic"),
        "invitations",
        type_="check",
    )


def downgrade() -> None:
    op.create_check_constraint(
        op.f("ck_invitations_ck_invitations_active_logic"),
        "invitations",
        "revoked_at IS NULL OR expires_at < now()",
    )