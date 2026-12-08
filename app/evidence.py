from datetime import date
from decimal import Decimal
import re

from flask import Blueprint, abort, flash, redirect, render_template, request, send_file, url_for
from flask_login import current_user, login_required

from .complaint_pdf import complaint_pdf
from .extensions import db
from .features import FEATURES
from .genai_analysis import AnalysisUnavailable, analyze, draft_complaint, redact
from .models import ComplaintReport, Incident, ScamAnalysis
from .screenshot_ocr import extract_screenshots

evidence_pages = Blueprint("evidence", __name__)


def _owned(model):
    return db.select(model).join(Incident, model.incident_id == Incident.id).where(
        Incident.user_id == current_user.id
    )


def _record(model, record_id):
    record = db.session.scalar(_owned(model).where(model.id == record_id))
    if record is None:
        abort(404)
    return record


def _recent(model):
    return db.session.scalars(_owned(model).order_by(model.created_at.desc(), model.id.desc()).limit(20)).all()


def _incident(title):
    incident = Incident(user_id=current_user.id, title=title, status="reviewed")
    db.session.add(incident)
    db.session.flush()
    return incident.id


def _switchable_render(template, feature=None, **values):
    return render_template(template, title=feature.title if feature else "Complaint draft",
                           workspace=True, features=FEATURES, feature=feature, **values)


def _consent():
    if request.form.get("consent") != "gemini":
        raise ValueError("Consent is required before sending redacted text to Gemini.")


def render_analysis(feature):
    conversation = ""
    issue = None
    status = 200
    if request.method == "POST":
        conversation = request.form.get("conversation", "").strip()
        try:
            if len(conversation) > 20000:
                raise ValueError("Use no more than 20,000 characters of conversation text.")
            if request.form.get("mode") == "extract":
                extracted = extract_screenshots(request.files.getlist("screenshots"))
                combined = "\n\n".join(filter(None, (conversation, extracted)))
                if len(combined) > 20000:
                    raise ValueError("Combined text exceeds 20,000 characters. Shorten the pasted text or upload fewer images.")
                conversation = combined
                flash("OCR completed. Review the text, correct errors, and remove any private details before analyzing.", "success")
            elif request.form.get("mode") == "analyze":
                _consent()
                if any(upload.filename for upload in request.files.getlist("screenshots")):
                    raise ValueError("Extract and review the selected screenshots before running Gemini analysis.")
                if len(redact(conversation)) < 10:
                    raise ValueError("Enter at least 10 characters of conversation text.")
                risk, summary, findings, actions = analyze(conversation)
                result = ScamAnalysis(incident_id=_incident("Scam conversation analysis"), threat=risk,
                                      summary=summary, findings=findings, actions=actions)
                db.session.add(result)
                db.session.commit()
                return redirect(url_for("evidence.analysis_detail", record_id=result.id), code=303)
            else:
                raise ValueError("Choose whether to extract text or analyze the conversation.")
        except ValueError as error:
            issue, status = str(error), 422
        except AnalysisUnavailable as error:
            issue, status = str(error), 503
    return _switchable_render("scam_analysis.html", feature, conversation=conversation,
                              history=_recent(ScamAnalysis), issue=issue), status


@evidence_pages.get("/analyses/<int:record_id>")
@login_required
def analysis_detail(record_id):
    result = _record(ScamAnalysis, record_id)
    feature = next(item for item in FEATURES if item.slug == "scam-analysis")
    return _switchable_render("scam_analysis.html", feature, result=result,
                              conversation="", history=_recent(ScamAnalysis))


def _complaint_facts(values):
    lengths = {"incident": 8000, "date": 10, "loss": 16, "evidence": 4000}
    if any(len(values[key]) > limit for key, limit in lengths.items()):
        raise ValueError("Shorten the incident or evidence text, or check the date and loss format.")
    if len(redact(values["incident"])) < 10:
        raise ValueError("Describe the incident in at least 10 characters.")
    if values["date"]:
        try:
            values["date"] = date.fromisoformat(values["date"]).isoformat()
        except ValueError:
            raise ValueError("Enter a valid incident date.") from None
    if values["loss"]:
        if not re.fullmatch(r"\d{1,12}(?:\.\d{1,2})?", values["loss"]):
            raise ValueError("Enter a nonnegative INR amount with up to two decimal places, or leave it blank.")
        values["loss"] = f"{Decimal(values['loss']):.2f}"
    return {key: redact(value) if key in {"incident", "evidence"} else value
            for key, value in values.items() if value}


def render_complaint(feature):
    values = {key: "" for key in ("incident", "date", "loss", "evidence")}
    issue = None
    status = 200
    if request.method == "GET" and "analysis" in request.args:
        record_id = request.args.get("analysis", type=int)
        if record_id is None:
            abort(404)
        result = _record(ScamAnalysis, record_id)
        values["evidence"] = "\n".join(finding["quote"] for finding in result.findings)
        flash("Quoted statements were copied from your analysis. Verify them and enter your own account of what happened.", "success")
    if request.method == "POST":
        values = {key: request.form.get(key, "").strip() for key in values}
        try:
            _consent()
            facts = _complaint_facts(values)
            draft = draft_complaint(facts)
            report = ComplaintReport(incident_id=_incident("Cybercrime complaint draft"),
                                     title="Cybercrime complaint draft", draft=draft)
            db.session.add(report)
            db.session.commit()
            return redirect(url_for("evidence.complaint_detail", record_id=report.id), code=303)
        except ValueError as error:
            issue, status = str(error), 422
        except AnalysisUnavailable as error:
            issue, status = str(error), 503
    return _switchable_render("complaint.html", feature, values=values,
                              history=_recent(ComplaintReport), issue=issue), status


@evidence_pages.route("/complaints/<int:record_id>", methods=["GET", "POST"])
@login_required
def complaint_detail(record_id):
    report = _record(ComplaintReport, record_id)
    draft = report.draft
    issue = None
    status = 200
    if request.method == "POST":
        draft = request.form.get("draft", "").strip()
        if not 10 <= len(draft) <= 16000:
            issue, status = "Use between 10 and 16,000 characters in the draft.", 422
        else:
            report.draft = redact(draft)
            if len(report.draft) < 10:
                abort(422)
            db.session.commit()
            flash("Draft saved. Review the saved text before downloading.", "success")
            return redirect(url_for("evidence.complaint_detail", record_id=report.id), code=303)
    feature = next(item for item in FEATURES if item.slug == "complaint")
    return _switchable_render("complaint.html", feature, report=report, draft=draft,
                              history=_recent(ComplaintReport), issue=issue), status


@evidence_pages.get("/complaints/<int:record_id>/pdf")
@login_required
def download_complaint(record_id):
    report = _record(ComplaintReport, record_id)
    try:
        document = complaint_pdf(report.draft)
    except ValueError as error:
        feature = next(item for item in FEATURES if item.slug == "complaint")
        return _switchable_render("complaint.html", feature, report=report, draft=report.draft,
                                  history=_recent(ComplaintReport), issue=str(error)), 503
    return send_file(document, mimetype="application/pdf", as_attachment=True,
                     download_name=f"cyberrevive-complaint-{report.id}.pdf", max_age=0)
