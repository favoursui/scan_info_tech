"""Keep a durable record of product images awaiting deletion."""
from alembic import op
import sqlalchemy as sa

revision = "0007"
down_revision = "0006"


def upgrade():
    op.create_table(
        "pending_image_deletions",
        sa.Column("public_id", sa.String(255), primary_key=True),
    )


def downgrade():
    op.drop_table("pending_image_deletions")
