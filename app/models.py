from flask_login import UserMixin
from sqlalchemy.dialects.postgresql import JSONB
from werkzeug.security import check_password_hash, generate_password_hash

from .extensions import db


class User(UserMixin, db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(254), nullable=False, unique=True)
    password_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, server_default=db.func.now())

    def set_password(self, password):
        self.password_hash = generate_password_hash(password, method="scrypt")

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


class Incident(db.Model):
    __tablename__ = "incidents"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    title = db.Column(db.String(160), nullable=False)
    description = db.Column(db.Text)
    status = db.Column(db.String(30), nullable=False, server_default="open")
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, server_default=db.func.now())


class IncidentRecord:
    id = db.Column(db.Integer, primary_key=True)
    incident_id = db.Column(db.ForeignKey("incidents.id", ondelete="CASCADE"), nullable=False, index=True)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, server_default=db.func.now())


class ScanResult(IncidentRecord, db.Model):
    __tablename__ = "scan_results"

    scan_type = db.Column(db.String(40), nullable=False)
    verdict = db.Column(db.String(40), nullable=False)
    details = db.Column(JSONB)


class ComplaintReport(IncidentRecord, db.Model):
    __tablename__ = "complaint_reports"

    title = db.Column(db.String(160), nullable=False)
    draft = db.Column(db.Text, nullable=False)


class DigitalAsset(IncidentRecord, db.Model):
    __tablename__ = "digital_assets"
    __table_args__ = (db.UniqueConstraint("incident_id", "id"),)

    label = db.Column(db.String(160), nullable=False)
    kind = db.Column(db.String(40), nullable=False)
    impact_status = db.Column(db.String(30), nullable=False, server_default="unknown")


class AssetRelationship(IncidentRecord, db.Model):
    __tablename__ = "asset_relationships"
    __table_args__ = (
        db.ForeignKeyConstraint(
            ["incident_id", "source_asset_id"], ["digital_assets.incident_id", "digital_assets.id"],
            name="fk_asset_relationship_source", ondelete="CASCADE",
        ),
        db.ForeignKeyConstraint(
            ["incident_id", "target_asset_id"], ["digital_assets.incident_id", "digital_assets.id"],
            name="fk_asset_relationship_target", ondelete="CASCADE",
        ),
        db.CheckConstraint("source_asset_id <> target_asset_id", name="distinct_assets"),
        db.UniqueConstraint("incident_id", "source_asset_id", "target_asset_id", "kind"),
    )

    source_asset_id = db.Column(db.Integer, nullable=False)
    target_asset_id = db.Column(db.Integer, nullable=False)
    kind = db.Column(db.String(40), nullable=False)


class RecoveryTask(IncidentRecord, db.Model):
    __tablename__ = "recovery_tasks"

    title = db.Column(db.String(160), nullable=False)
    guidance = db.Column(db.Text)
    completed_at = db.Column(db.DateTime(timezone=True))


class ScamAnalysis(IncidentRecord, db.Model):
    __tablename__ = "scam_analyses"
    __table_args__ = (
        db.CheckConstraint("threat IN ('low-risk', 'suspicious', 'high-risk', 'unknown')",
                           name="valid_threat"),
    )

    threat = db.Column(db.String(20), nullable=False)
    summary = db.Column(db.Text, nullable=False)
    findings = db.Column(JSONB, nullable=False)
    actions = db.Column(JSONB, nullable=False)


class DamageAssessment(IncidentRecord, db.Model):
    """One immutable version, including its evidence, answers and graph."""
    __tablename__ = "damage_assessments"

    snapshot = db.Column(JSONB, nullable=False)


class RecoveryPlan(IncidentRecord, db.Model):
    __tablename__ = "recovery_plans"
    __table_args__ = (db.UniqueConstraint("incident_id"),)


class RecoveryVersion(db.Model):
    __tablename__ = "recovery_versions"

    id = db.Column(db.Integer, primary_key=True)
    plan_id = db.Column(db.ForeignKey("recovery_plans.id", ondelete="CASCADE"), nullable=False, index=True)
    assessment_id = db.Column(db.ForeignKey("damage_assessments.id", ondelete="CASCADE"),
                              nullable=False, unique=True)
    tasks = db.Column(JSONB, nullable=False)
    assistance = db.Column(JSONB, nullable=False)
    revision = db.Column(db.Integer, nullable=False, default=1)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, server_default=db.func.now())


class RecoveryEvent(db.Model):
    __tablename__ = "recovery_events"

    id = db.Column(db.Integer, primary_key=True)
    version_id = db.Column(db.ForeignKey("recovery_versions.id", ondelete="CASCADE"), nullable=False, index=True)
    changes = db.Column(JSONB, nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, server_default=db.func.now())
