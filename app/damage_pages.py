from flask import Blueprint, abort, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from pydantic import ValidationError

from .damage import ACCOUNTS, COLORS, QUESTIONS, Context, Source, assess, topics_for
from .extensions import db
from .features import FEATURES, FEATURES_BY_SLUG
from .models import DamageAssessment, Incident, RecoveryVersion, ScamAnalysis, ScanResult
from .recovery_pages import adapt_after_save, versions

maps = Blueprint("maps", __name__, url_prefix="/damage-maps")


def owned(model):
    return db.select(model).join(Incident).where(Incident.user_id == current_user.id)


def get_revision(key):
    if key > 2147483647:
        abort(404)
    row = db.session.scalar(owned(DamageAssessment).where(DamageAssessment.id == key))
    if row is None:
        abort(404)
    return row


def source_choices():
    choices = {}
    dates = {}
    for model, label, rating in ((ScanResult, ScanResult.scan_type, ScanResult.verdict),
                                 (ScamAnalysis, db.literal("conversation"), ScamAnalysis.threat)):
        query = owned(model).with_only_columns(model.id, model.created_at, label, rating)
        for key, created, kind, verdict in db.session.execute(query.order_by(model.id.desc())):
            ref = f"{kind}-{key}"
            choices[ref] = Source(kind=kind, id=key, verdict=verdict)
            dates[ref] = created
    return choices, dates


@maps.route("/<int:key>", methods=["GET", "POST"])
@login_required
def revision(key):
    return render_damage(get_revision(key))


@maps.post("/<int:key>/delete")
@login_required
def delete(key):
    row = get_revision(key)
    db.session.execute(db.delete(Incident).where(
        Incident.user_id == current_user.id, Incident.id == row.incident_id))
    db.session.commit()
    return redirect(url_for("pages.feature", slug="damage-map"))


def render_damage(row=None):
    feature = FEATURES_BY_SLUG["damage-map"]
    choices, dates = source_choices()
    data = row.snapshot if row else None
    previous = data["context"] if data else {}
    source = previous.get("source")
    selected = f"{source['kind']}-{source['id']}" if source else ""
    if not row and request.method == "GET" and "source" in request.args:
        selected = request.args["source"]
        if selected not in choices:
            abort(404)
    answers = previous.get("answers", {})
    account = previous.get("account", "unknown")
    error = None
    if request.method == "POST":
        form = request.form
        selected = form.get("source", "")
        if selected and selected not in choices:
            abort(404)
        answers = {k: form.get(k, "unknown") for k in QUESTIONS}
        account = form.get("account", "unknown")
        description = form.get("description", "").strip()
        if len(form.get("description", "")) > 2000:
            error = "Keep the description within 2,000 characters."
        elif any(len(form.getlist(k)) != 1 for k in form):
            error = "Duplicate answers received. Reload the form."
        elif answers["social"] == "yes" and answers["linked"] == "no":
            error = "A social recovery login counts as a linked service. Review both answers."
        else:
            topics = previous.get("topics", [])
            if description or form.get("clear") == "yes":
                topics = topics_for(description)
            try:
                context = Context(answers=answers, topics=topics, account=account,
                                  source=choices.get(selected))
            except ValidationError:
                error = "Choose a listed account type and answer each question with Yes, No or Unsure."
        if not error:
            owner = current_user.id
            incident_id = row.incident_id if row else None
            db.session.rollback()  # Release the database connection during remote analysis.
            result = assess(context, consent=form.get("consent") == "yes")
            title = "Damage map · " + result["category"]
            if row:
                incident = db.session.scalar(db.select(Incident).where(
                    Incident.id == incident_id, Incident.user_id == owner).with_for_update())
                if not incident:
                    abort(404)
                incident.title = title
            else:
                incident = Incident(user_id=owner, title=title)
                db.session.add(incident)
                db.session.flush()
            saved = DamageAssessment(incident_id=incident.id, snapshot=result)
            db.session.add(saved)
            db.session.flush()
            key = saved.id
            if row:
                adapt_after_save(saved)
            db.session.commit()
            return redirect(url_for("maps.revision", key=key))
    history = db.session.execute(owned(DamageAssessment).with_only_columns(
        DamageAssessment.id, DamageAssessment.incident_id, DamageAssessment.created_at,
        DamageAssessment.snapshot["category"].astext.label("category"),
        DamageAssessment.snapshot["risk"].astext.label("risk")
    ).order_by(DamageAssessment.id.desc())).all()
    plan = db.session.scalar(versions().where(RecoveryVersion.assessment_id == row.id)) if row else None
    return render_template("damage.html", title=feature.title, workspace=True, feature=feature, plan=plan,
                           features=FEATURES, row=row, data=data, history=history, sources=choices,
                           selected=selected, dates=dates, answers=answers, account=account, accounts=ACCOUNTS,
                           questions=QUESTIONS, colors=COLORS, error=error), 422 if error else 200
