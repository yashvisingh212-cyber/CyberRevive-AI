import os
import re
from pathlib import Path

from flask import current_app, render_template, request
from flask_login import current_user

from .extensions import db
from .features import FEATURES
from .link_scan import assess_url
from .models import Incident, ScanResult
from .phishing import analyze_message
from .qr_scan import decode_qr

SCAN_LABELS = {"phishing": "Message", "url": "URL", "qr": "QR code"}


def scan_query(user_id):
    return db.select(ScanResult).join(Incident).where(Incident.user_id == user_id)


def render_scan(feature):
    result = decoded = error = None
    status = 200
    if request.method == "POST":
        try:
            scan_type, result, decoded = process_scan(feature.slug)
        except ValueError as exc:
            error, status = str(exc), 422
        else:
            # Store derived findings only. Do not retain raw messages, URLs, QR text, or uploads.
            incident = Incident(user_id=current_user.id, title=f"{SCAN_LABELS[scan_type]} scan",
                                status="reviewed")
            db.session.add(incident)
            db.session.flush()
            details = {"evidence": result["evidence"]}
            for field in ("prediction", "confidence", "reputation"):
                if field in result:
                    details[field] = result[field]
            db.session.add(ScanResult(incident_id=incident.id, scan_type=scan_type,
                                      verdict=result["risk"], details=details))
            db.session.commit()
    return render_template("scan.html", title=feature.title, feature=feature, features=FEATURES,
                           workspace=True, result=result, decoded=decoded, error=error), status


def process_scan(slug):
    if slug == "phishing":
        message = request.form.get("message", "").strip()
        if not 10 <= len(message) <= 12000:
            raise ValueError("Paste between 10 and 12,000 characters of message text.")
        artifact = Path(current_app.instance_path) / "phishing.joblib"
        return "phishing", analyze_message(message, artifact), None

    consent = request.form.get("consent") == "public"
    api_key = os.environ.get("VIRUSTOTAL_API_KEY", "").strip()
    mode = request.form.get("mode")
    if mode == "url":
        return "url", assess_url(request.form.get("url", ""), api_key, consent), None
    if mode == "qr":
        upload = request.files.get("image")
        if not upload or not upload.filename:
            raise ValueError("Choose a PNG or JPEG image with one QR code.")
        decoded = decode_qr(upload)
        # Recognize explicit HTTP URLs and common scheme-less domain URLs.
        candidate = decoded.strip()
        if re.match(r"(?i)^https?://|^[\w-]+(?:\.[\w-]+)+(?:[/:?#]|$)", candidate):
            try:
                result = assess_url(candidate, api_key, consent)
            except ValueError:
                result = {
                    "risk": "unknown", "evidence": ["The QR payload resembles an invalid web address."],
                    "advice": "Keep the decoded content closed and verify the source before using it.",
                }
        else:
            result = {
                "risk": "unknown", "evidence": ["Decoded content was not recognized as a web URL."],
                "advice": "Verify the source before using the decoded content.",
            }
        return "qr", result, decoded
    raise ValueError("Choose a URL or QR scan.")
