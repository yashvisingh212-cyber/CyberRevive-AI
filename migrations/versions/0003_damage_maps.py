"""Private, versioned damage assessments."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

revision = "0003_damage_maps"
down_revision = "0002_scam_analysis"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "damage_assessments",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("incident_id", sa.Integer(),
                  sa.ForeignKey("incidents.id", ondelete="CASCADE"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("snapshot", JSONB(), nullable=False),
    )
    op.create_index("ix_damage_assessments_incident_id", "damage_assessments", ["incident_id"])


def downgrade():
    op.drop_table("damage_assessments")
