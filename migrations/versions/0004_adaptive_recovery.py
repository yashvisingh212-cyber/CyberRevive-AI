"""One plan per incident with assessment versions and activity history."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

revision = "0004_adaptive_recovery"
down_revision = "0003_damage_maps"
branch_labels = None
depends_on = None


def _id():
    return sa.Column("id", sa.Integer(), primary_key=True)


def _created():
    return sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now())


def _reference(name, table):
    return sa.Column(name, sa.Integer(), sa.ForeignKey(table + ".id", ondelete="CASCADE"), nullable=False)


def upgrade():
    op.create_table("recovery_plans", _id(), _created(), _reference("incident_id", "incidents"),
                    sa.UniqueConstraint("incident_id"))
    op.create_index("ix_recovery_plans_incident_id", "recovery_plans", ["incident_id"])
    op.create_table("recovery_versions", _id(), _created(), _reference("plan_id", "recovery_plans"),
                    _reference("assessment_id", "damage_assessments"), sa.UniqueConstraint("assessment_id"),
                    sa.Column("tasks", JSONB(), nullable=False),
                    sa.Column("assistance", JSONB(), nullable=False),
                    sa.Column("revision", sa.Integer(), nullable=False))
    op.create_index("ix_recovery_versions_plan_id", "recovery_versions", ["plan_id"])
    op.create_table("recovery_events", _id(), _created(), _reference("version_id", "recovery_versions"),
                    sa.Column("changes", JSONB(), nullable=False))
    op.create_index("ix_recovery_events_version_id", "recovery_events", ["version_id"])


def downgrade():
    op.drop_table("recovery_events")
    op.drop_table("recovery_versions")
    op.drop_table("recovery_plans")
