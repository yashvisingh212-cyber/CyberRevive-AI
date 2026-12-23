from flask import Blueprint, abort, flash, redirect, render_template, request, session, url_for
from flask_login import current_user, login_required, login_user, logout_user
from sqlalchemy.exc import IntegrityError
from werkzeug.security import check_password_hash, generate_password_hash

from .damage_pages import render_damage
from .evidence import render_analysis, render_complaint
from .extensions import db
from .features import FEATURES, FEATURES_BY_SLUG
from .forms import LoginForm, RegistrationForm
from .models import ComplaintReport, Incident, RecoveryTask, ScanResult, User
from .recovery import progress
from .recovery_pages import current_versions, render_recovery
from .scans import SCAN_LABELS, render_scan, scan_query

pages = Blueprint("pages", __name__)
DUMMY_PASSWORD_HASH = generate_password_hash("unusable-placeholder", method="scrypt")


@pages.get("/")
def home():
    return render_template("home.html", title="Cyber Fraud Detection & Recovery", features=FEATURES)


@pages.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("pages.dashboard"))
    form = LoginForm()
    if form.validate_on_submit():
        user = db.session.scalar(db.select(User).where(User.email == form.email.data))
        password_hash = user.password_hash if user else DUMMY_PASSWORD_HASH
        valid_password = check_password_hash(password_hash, form.password.data)
        if user and valid_password:
            session.clear()
            login_user(user)
            session.permanent = True
            return redirect(url_for("pages.dashboard"), code=303)
        flash("Email or password is incorrect.", "error")
    status = (401 if not form.errors else 422) if request.method == "POST" else 200
    return render_template("account.html", title="Sign in", form=form, registering=False), status


@pages.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("pages.dashboard"))
    form = RegistrationForm()
    if form.validate_on_submit():
        if db.session.scalar(db.select(User.id).where(User.email == form.email.data)) is not None:
            form.email.errors.append("An account already uses this email address.")
        else:
            user = User(full_name=form.full_name.data, email=form.email.data)
            user.set_password(form.password.data)
            db.session.add(user)
            try:
                db.session.commit()
            except IntegrityError as error:
                db.session.rollback()
                if getattr(getattr(error.orig, "diag", None), "constraint_name", None) != "uq_users_email":
                    raise
                form.email.errors.append("An account already uses this email address.")
            else:
                flash("Account created. Sign in to continue.", "success")
                return redirect(url_for("pages.login"), code=303)
    status = 422 if request.method == "POST" else 200
    return render_template("account.html", title="Create account", form=form, registering=True), status


@pages.post("/logout")
@login_required
def logout():
    logout_user()
    session.clear()
    flash("You have signed out.", "success")
    return redirect(url_for("pages.login"), code=303)


@pages.get("/profile")
@login_required
def profile():
    return render_template("profile.html", title="Profile", workspace=True, features=FEATURES)


def recent_records(model, user_id):
    return db.select(model).join(Incident, model.incident_id == Incident.id).where(
        Incident.user_id == user_id
    )


@pages.get("/dashboard")
@login_required
def dashboard():
    user_id = current_user.id
    incidents = db.session.scalars(db.select(Incident).where(Incident.user_id == user_id)
                                   .order_by(Incident.created_at.desc(), Incident.id.desc()).limit(5)).all()
    activity = [(item.created_at, "Incident recorded", item.title) for item in incidents]
    for model, action, label in (
        (ScanResult, "Scan recorded", "scan_type"),
        (ComplaintReport, "Complaint drafted", "title"),
        (RecoveryTask, "Recovery task added", "title"),
    ):
        records = db.session.scalars(recent_records(model, user_id)
                                    .order_by(model.created_at.desc(), model.id.desc()).limit(5))
        activity.extend((item.created_at, action, getattr(item, label)) for item in records)
    completed = db.session.scalars(recent_records(RecoveryTask, user_id)
                                   .where(RecoveryTask.completed_at.is_not(None))
                                   .order_by(RecoveryTask.completed_at.desc(), RecoveryTask.id.desc()).limit(5))
    activity.extend((item.completed_at, "Recovery task completed", item.title) for item in completed)
    total_tasks, completed_tasks = db.session.execute(
        db.select(db.func.count(RecoveryTask.id), db.func.count(RecoveryTask.completed_at))
        .join(Incident, RecoveryTask.incident_id == Incident.id)
        .where(Incident.user_id == user_id)
    ).one()
    for version in current_versions():
        stats = progress(version.tasks)
        total_tasks += stats["total"]
        completed_tasks += stats["done"]
        activity.append((version.created_at, "Recovery plan", f"Assessment #{version.assessment_id}"))
    activity.sort(key=lambda item: item[0], reverse=True)
    scan_counts = dict(db.session.execute(
        scan_query(user_id).with_only_columns(ScanResult.verdict, db.func.count(ScanResult.id))
        .group_by(ScanResult.verdict)
    ).all())
    return render_template("dashboard.html", title="Dashboard", features=FEATURES, workspace=True,
                           incidents=incidents, activity=activity[:5],
                           total_tasks=total_tasks, completed_tasks=completed_tasks,
                           scan_counts=scan_counts, scan_total=sum(scan_counts.values()))


@pages.get("/scans")
@login_required
def scan_history():
    scans = db.session.scalars(scan_query(current_user.id)
                              .order_by(ScanResult.created_at.desc(), ScanResult.id.desc()).limit(30))
    return render_template("scan_history.html", title="Scan history", workspace=True,
                           features=FEATURES, scans=scans.all(), labels=SCAN_LABELS)


@pages.route("/features/<slug>", methods=["GET", "POST"])
@login_required
def feature(slug):
    selected = FEATURES_BY_SLUG.get(slug)
    if selected is None:
        abort(404)
    if slug == "scam-analysis":
        return render_analysis(selected)
    if slug == "complaint":
        return render_complaint(selected)
    if slug == "damage-map":
        return render_damage()
    if slug == "recovery":
        return render_recovery()
    if selected.enabled:
        return render_scan(selected)
    if request.method == "POST":
        abort(405)
    return render_template("feature.html", title=selected.title, feature=selected,
                           features=FEATURES, workspace=True)
