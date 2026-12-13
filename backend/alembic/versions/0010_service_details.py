"""Allow descriptions and custom photography on service cards."""
from alembic import op
import sqlalchemy as sa

revision = "0010"
down_revision = "0009"


def upgrade():
    op.add_column("services", sa.Column("description", sa.String(300)))
    op.add_column("services", sa.Column("image_url", sa.String(1024)))


def downgrade():
    op.drop_column("services", "image_url")
    op.drop_column("services", "description")
