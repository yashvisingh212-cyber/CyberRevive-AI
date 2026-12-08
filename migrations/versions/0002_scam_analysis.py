"""Store user-owned scam analysis findings.

Revision ID: 0002_scam_analysis
Revises: 0001_phase_two
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision = "0002_scam_analysis"
down_revision = "0001_phase_two"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "scam_analyses",
        sa.Column("threat", sa.String(length=20), nullable=False),
        sa.Column("summary", sa.Text(), nullable=False),
        sa.Column("findings", postgresql.JSONB(), nullable=False),
        sa.Column("actions", postgresql.JSONB(), nullable=False),
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("incident_id", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("threat IN ('low-risk', 'suspicious', 'high-risk', 'unknown')",
                           name=op.f("ck_scam_analyses_valid_threat")),
        sa.ForeignKeyConstraint(["incident_id"], ["incidents.id"], ondelete="CASCADE",
                                name=op.f("fk_scam_analyses_incident_id_incidents")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_scam_analyses")),
    )
    op.create_index(op.f("ix_scam_analyses_incident_id"), "scam_analyses", ["incident_id"])


def downgrade():
    op.drop_index(op.f("ix_scam_analyses_incident_id"), table_name="scam_analyses")
    op.drop_table("scam_analyses")
