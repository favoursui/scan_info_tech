"""Track incorrect submissions for each reset code."""
from alembic import op
import sqlalchemy as sa

revision = "0008"
down_revision = "0007"


def upgrade():
    op.add_column("users", sa.Column("password_reset_attempts", sa.Integer(), nullable=False, server_default="0"))


def downgrade():
    op.drop_column("users", "password_reset_attempts")
