"""Create users, incidents and incident records."""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0001_phase_two"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    op.create_table('users',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('full_name', sa.String(length=120), nullable=False),
    sa.Column('email', sa.String(length=254), nullable=False),
    sa.Column('password_hash', sa.String(length=255), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_users')),
    sa.UniqueConstraint('email', name=op.f('uq_users_email'))
    )
    op.create_table('incidents',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('user_id', sa.Integer(), nullable=False),
    sa.Column('title', sa.String(length=160), nullable=False),
    sa.Column('description', sa.Text(), nullable=True),
    sa.Column('status', sa.String(length=30), server_default='open', nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_incidents_user_id_users'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_incidents'))
    )
    op.create_index(op.f('ix_incidents_user_id'), 'incidents', ['user_id'], unique=False)
    op.create_table('complaint_reports',
    sa.Column('title', sa.String(length=160), nullable=False),
    sa.Column('draft', sa.Text(), nullable=False),
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('incident_id', sa.Integer(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['incident_id'], ['incidents.id'], name=op.f('fk_complaint_reports_incident_id_incidents'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_complaint_reports'))
    )
    op.create_index(op.f('ix_complaint_reports_incident_id'), 'complaint_reports', ['incident_id'], unique=False)
    op.create_table('digital_assets',
    sa.Column('label', sa.String(length=160), nullable=False),
    sa.Column('kind', sa.String(length=40), nullable=False),
    sa.Column('impact_status', sa.String(length=30), server_default='unknown', nullable=False),
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('incident_id', sa.Integer(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['incident_id'], ['incidents.id'], name=op.f('fk_digital_assets_incident_id_incidents'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_digital_assets')),
    sa.UniqueConstraint('incident_id', 'id', name=op.f('uq_digital_assets_incident_id'))
    )
    op.create_index(op.f('ix_digital_assets_incident_id'), 'digital_assets', ['incident_id'], unique=False)
    op.create_table('recovery_tasks',
    sa.Column('title', sa.String(length=160), nullable=False),
    sa.Column('guidance', sa.Text(), nullable=True),
    sa.Column('completed_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('incident_id', sa.Integer(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['incident_id'], ['incidents.id'], name=op.f('fk_recovery_tasks_incident_id_incidents'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_recovery_tasks'))
    )
    op.create_index(op.f('ix_recovery_tasks_incident_id'), 'recovery_tasks', ['incident_id'], unique=False)
    op.create_table('scan_results',
    sa.Column('scan_type', sa.String(length=40), nullable=False),
    sa.Column('verdict', sa.String(length=40), nullable=False),
    sa.Column('details', postgresql.JSONB(), nullable=True),
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('incident_id', sa.Integer(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['incident_id'], ['incidents.id'], name=op.f('fk_scan_results_incident_id_incidents'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_scan_results'))
    )
    op.create_index(op.f('ix_scan_results_incident_id'), 'scan_results', ['incident_id'], unique=False)
    op.create_table('asset_relationships',
    sa.Column('source_asset_id', sa.Integer(), nullable=False),
    sa.Column('target_asset_id', sa.Integer(), nullable=False),
    sa.Column('kind', sa.String(length=40), nullable=False),
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('incident_id', sa.Integer(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint('source_asset_id <> target_asset_id', name=op.f('ck_asset_relationships_distinct_assets')),
    sa.ForeignKeyConstraint(['incident_id', 'source_asset_id'], ['digital_assets.incident_id', 'digital_assets.id'], name='fk_asset_relationship_source', ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['incident_id', 'target_asset_id'], ['digital_assets.incident_id', 'digital_assets.id'], name='fk_asset_relationship_target', ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['incident_id'], ['incidents.id'], name=op.f('fk_asset_relationships_incident_id_incidents'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_asset_relationships')),
    sa.UniqueConstraint('incident_id', 'source_asset_id', 'target_asset_id', 'kind', name=op.f('uq_asset_relationships_incident_id'))
    )
    op.create_index(op.f('ix_asset_relationships_incident_id'), 'asset_relationships', ['incident_id'], unique=False)


def downgrade():
    op.drop_index(op.f('ix_asset_relationships_incident_id'), table_name='asset_relationships')
    op.drop_table('asset_relationships')
    op.drop_index(op.f('ix_scan_results_incident_id'), table_name='scan_results')
    op.drop_table('scan_results')
    op.drop_index(op.f('ix_recovery_tasks_incident_id'), table_name='recovery_tasks')
    op.drop_table('recovery_tasks')
    op.drop_index(op.f('ix_digital_assets_incident_id'), table_name='digital_assets')
    op.drop_table('digital_assets')
    op.drop_index(op.f('ix_complaint_reports_incident_id'), table_name='complaint_reports')
    op.drop_table('complaint_reports')
    op.drop_index(op.f('ix_incidents_user_id'), table_name='incidents')
    op.drop_table('incidents')
    op.drop_table('users')
