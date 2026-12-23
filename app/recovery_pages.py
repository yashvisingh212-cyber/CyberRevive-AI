"""Authenticated recovery workflow. Lock the owning incident before mutations."""
from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from .damage import QUESTIONS
from .extensions import db
from .features import FEATURES, FEATURES_BY_SLUG
from .models import DamageAssessment, Incident, RecoveryEvent, RecoveryPlan, RecoveryVersion
from .recovery import (ACTIONS, PRIORITIES, STATUSES, DONE, NA, UNABLE, blockers, build_tasks,
                       change_status, guidance, progress, reconcile)

recovery = Blueprint("recovery", __name__, url_prefix="/recovery")


def assessments():
    return db.select(DamageAssessment).join(Incident).where(Incident.user_id == current_user.id)


def versions():
    return (db.select(RecoveryVersion).select_from(RecoveryVersion).join(RecoveryPlan).join(Incident)
            .join(DamageAssessment, (DamageAssessment.id == RecoveryVersion.assessment_id)
                  & (DamageAssessment.incident_id == Incident.id))
            .where(Incident.user_id == current_user.id).order_by(RecoveryVersion.assessment_id.desc()))


def current_versions():
    latest = (versions().order_by(None)
              .with_only_columns(db.func.max(RecoveryVersion.assessment_id), maintain_column_froms=True)
              .group_by(RecoveryVersion.plan_id))
    return db.session.scalars(versions().where(RecoveryVersion.assessment_id.in_(latest)))


def page(**values):
    feature = FEATURES_BY_SLUG["recovery"]
    return render_template("recovery.html", title=feature.title, feature=feature,
                           features=FEATURES, workspace=True, library=ACTIONS, priorities=PRIORITIES,
                           statuses=STATUSES, questions=QUESTIONS, progress=progress, blockers=blockers,
                           **values)


def record(row, messages, **values):
    db.session.add(RecoveryEvent(version_id=row.id, changes=dict(messages=messages, **values)))


def append_version(plan, assessment, tasks=None, assistance=None):
    previous = db.session.scalars(versions().where(
        RecoveryVersion.plan_id == plan.id, RecoveryVersion.assessment_id < assessment.id)).all()
    tasks = tasks or build_tasks(assessment.snapshot)
    old = previous[0].tasks if previous else {}
    reconcile(tasks, old)
    earlier = {k for row in previous for k, t in row.tasks.items() if t["status"] == DONE}
    for k in earlier - old.keys():
        if k in tasks:
            tasks[k]["review"] = True
    row = RecoveryVersion(plan_id=plan.id, assessment_id=assessment.id, tasks=tasks,
                          assistance=assistance or guidance(assessment.snapshot, tasks))
    db.session.add(row)
    db.session.flush()
    messages = [f"Plan generated from assessment #{assessment.id}."]
    if previous:
        for label, keys in (
            ("Added", [k for k in tasks if k not in old]),
            ("No longer indicated", [k for k in old if k not in tasks]),
            ("Review after changed evidence", [k for k in tasks if tasks[k]["review"]]),
            ("Priority changed", [k for k in tasks if k in old and old[k]["priority"] != tasks[k]["priority"]]),
            ("Prerequisites changed", [k for k in tasks if k in old and old[k]["requires"] != tasks[k]["requires"]]),
            ("Reopened after changed evidence", [k for k in tasks if k in old and
                                                  tasks[k]["status"] != old[k]["status"] and not tasks[k]["review"]]),
        ):
            if keys:
                messages.append(label + " — " + " · ".join(ACTIONS[k][0] for k in keys))
        if len(messages) == 1:
            messages.append("Existing priorities and progress carried forward.")
    record(row, messages, mode=row.assistance["mode"])
    return row


def adapt_after_save(assessment):
    # Called inside the map's transaction with its incident already locked.
    plan = db.session.scalar(db.select(RecoveryPlan).join(Incident).where(
        Incident.user_id == current_user.id, RecoveryPlan.incident_id == assessment.incident_id))
    if plan:
        row = append_version(plan, assessment)
        flash("Recovery plan updated locally. Check the new version for changed actions.")
        return row.id


def lock_incident(key):
    incident = db.session.scalar(db.select(Incident).where(
        Incident.id == key, Incident.user_id == current_user.id).with_for_update())
    if not incident:
        abort(404)
    return incident


def integer(value):
    if not value or not value.isascii() or not value.isdigit() or len(value) > 10 or int(value) > 2147483647:
        abort(400)
    return int(value)


def validate_form(allowed):
    if any(k not in allowed or len(request.form.getlist(k)) != 1 for k in request.form):
        abort(400)


def render_recovery():
    if request.method == "GET":
        choices = db.session.scalars(assessments().order_by(DamageAssessment.id.desc())).all()
        return page(choices=choices, lookup={c.id: c for c in choices},
                    plans=list(current_versions()), row=None)
    validate_form({"csrf_token", "assessment", "consent"})
    if "consent" in request.form and request.form["consent"] != "yes":
        abort(400)
    key = integer(request.form.get("assessment"))
    source = db.session.scalar(assessments().where(DamageAssessment.id == key))
    if not source:
        abort(404)
    incident_id, data = source.incident_id, source.snapshot
    existing = db.session.scalar(versions().where(RecoveryVersion.assessment_id == key))
    if existing and db.session.scalar(assessments().where(DamageAssessment.incident_id == incident_id,
                                                          DamageAssessment.id > key).limit(1)):
        # Historical versions are immutable. Do not request AI assistance for a saved archive.
        return redirect(url_for("recovery.detail", key=existing.id), 303)
    try:
        tasks = build_tasks(data)
    except ValueError:
        return render_template("error.html", title="Invalid assessment",
                               message="This map cannot be validated. Update the damage map and try again."), 422
    db.session.rollback()
    brief = guidance(data, tasks, request.form.get("consent") == "yes")
    incident = lock_incident(incident_id)
    source = db.session.scalar(assessments().where(DamageAssessment.id == key,
                                                   DamageAssessment.incident_id == incident.id))
    if not source:
        abort(404)
    plan = db.session.scalar(db.select(RecoveryPlan).where(RecoveryPlan.incident_id == incident.id))
    if not plan:
        plan = RecoveryPlan(incident_id=incident.id)
        db.session.add(plan)
        db.session.flush()
    row = db.session.scalar(versions().where(RecoveryVersion.assessment_id == key))
    latest = db.session.scalar(assessments().where(DamageAssessment.incident_id == incident.id)
                               .order_by(DamageAssessment.id.desc()).limit(1))
    if not row:
        row = append_version(plan, source, tasks, brief)
    elif latest.id == key and request.form.get("consent") == "yes":
        row.assistance = brief
        row.revision += 1
        record(row, ["Explanation refreshed. Tasks and progress are unchanged."], mode=brief["mode"])
    row_id = row.id
    if latest.id != key and not db.session.scalar(versions().where(RecoveryVersion.assessment_id == latest.id)):
        try:
            append_version(plan, latest)
        except ValueError:
            db.session.rollback()
            return render_template("error.html", title="Invalid latest assessment",
                                   message="Update the latest damage map before generating a plan."), 422
    db.session.commit()
    return redirect(url_for("recovery.detail", key=row_id), 303)


@recovery.route("/<int:key>", methods=["GET", "POST"])
@login_required
def detail(key):
    if key > 2147483647:
        abort(404)
    incident_id = db.session.scalar(versions().with_only_columns(Incident.id, maintain_column_froms=True)
                                    .where(RecoveryVersion.id == key))
    if not incident_id:
        abort(404)
    if request.method == "POST":
        lock_incident(incident_id)
    history = db.session.scalars(versions().where(Incident.id == incident_id)).all()
    row = next((v for v in history if v.id == key), None)
    if not row:
        abort(404)
    current = history[0].id == key
    if request.method == "POST":
        validate_form({"csrf_token", "task", "status", "revision"})
        if not current or integer(request.form.get("revision")) != row.revision:
            return render_template("error.html", title="Plan changed",
                                   message="Open the latest recovery plan before saving your update."), 409
        task, status = request.form.get("task"), request.form.get("status")
        try:
            updated = change_status(row.tasks, task, status)
        except ValueError as exc:
            return render_template("error.html", title="Cannot save status", message=str(exc)), 422
        if updated != row.tasks:
            before, after = progress(row.tasks), progress(updated)
            changes = {k: [row.tasks[k]["status"], t["status"]] for k, t in updated.items()
                       if row.tasks[k] != t}
            messages = [f"{ACTIONS[k][0]} · {a} → {b}" for k, (a, b) in changes.items()]
            for k in after["ready"]:
                if k != task and k not in before["ready"]:
                    messages.append("Now available — " + ACTIONS[k][0])
            if status == NA:
                messages.append("Excluded from progress. This does not satisfy prerequisites.")
            if status == UNABLE:
                messages.append(ACTIONS[task][3])
            if after["next"] and after["next"] != before["next"]:
                messages.append("Next — " + ACTIONS[after["next"]][0])
            record(row, messages, statuses=changes)
            row.tasks = updated
            row.revision += 1
            flash("Progress saved. See the latest activity for changes.")
        db.session.commit()
        return redirect(url_for("recovery.detail", key=key), 303)
    source = db.session.scalar(assessments().where(DamageAssessment.id == row.assessment_id))
    events = db.session.scalars(db.select(RecoveryEvent).where(
        RecoveryEvent.version_id.in_([v.id for v in history])).order_by(RecoveryEvent.id.desc())).all()
    latest_change = next((e for e in events if e.version_id == row.id), None)
    return page(row=row, history=history, current=current, data=source.snapshot, events=events,
                latest_change=latest_change,
                stats=progress(row.tasks), assets=sorted({t["asset"] for t in row.tasks.values()}))
