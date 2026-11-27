"""username_unique

Revision ID: 7c750195ac3d
Revises: 3a6ca3022059
Create Date: 2026-11-27 10:57:51.302064

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '7c750195ac3d'
down_revision: Union[str, Sequence[str], None] = '3a6ca3022059'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    naming_convention = {"uq": "uq_%(table_name)s_%(column_0_name)s"}
    with op.batch_alter_table(
        "users", schema=None, naming_convention=naming_convention, recreate="always"
    ) as batch_op:
        batch_op.drop_constraint("uq_users_fullname", type_="unique")
        batch_op.create_unique_constraint("uq_users_username", ["username"])


def downgrade() -> None:
    """Downgrade schema."""
    naming_convention = {"uq": "uq_%(table_name)s_%(column_0_name)s"}
    with op.batch_alter_table(
        "users", schema=None, naming_convention=naming_convention, recreate="always"
    ) as batch_op:
        batch_op.drop_constraint("uq_users_username", type_="unique")
        batch_op.create_unique_constraint("uq_users_fullname", ["fullname"])
