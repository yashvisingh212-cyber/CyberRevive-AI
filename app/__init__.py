import os
from datetime import timedelta

from dotenv import load_dotenv
from flask import Flask, render_template, request
from flask_wtf.csrf import CSRFError
from sqlalchemy.engine import make_url
from sqlalchemy.exc import ArgumentError, SQLAlchemyError

from .damage_pages import maps
from .evidence import evidence_pages
from .extensions import csrf, db, login_manager, migrate
from .models import User
from .recovery_pages import recovery
from .routes import pages


def create_app(config=None):
    load_dotenv()
    app = Flask(__name__)
    app.config.from_mapping(
        SECRET_KEY=os.getenv("SECRET_KEY"),
        SQLALCHEMY_DATABASE_URI=os.getenv("DATABASE_URL"),
        SQLALCHEMY_ENGINE_OPTIONS={"pool_pre_ping": True, "hide_parameters": True},
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=os.getenv("SESSION_COOKIE_SECURE", "").lower() == "true",
        PERMANENT_SESSION_LIFETIME=timedelta(hours=2),
        SESSION_REFRESH_EACH_REQUEST=False,
        MAX_CONTENT_LENGTH=64 * 1024,
        MAX_FORM_PARTS=12,
    )
    if config:
        app.config.update(config)
    if not app.config["SECRET_KEY"] or len(app.config["SECRET_KEY"]) < 32:
        raise RuntimeError("Set SECRET_KEY to a random value of at least 32 characters in .env.")
    try:
        database_url = make_url(app.config["SQLALCHEMY_DATABASE_URI"])
    except ArgumentError:
        raise RuntimeError("Set a valid PostgreSQL DATABASE_URL in .env.") from None
    if database_url.drivername != "postgresql+psycopg" or not database_url.database:
        raise RuntimeError("DATABASE_URL must use postgresql+psycopg and include a database name.")

    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    @app.before_request
    def set_evidence_upload_limits():
        if request.method != "POST":
            return
        if request.endpoint == "pages.feature":
            slug = request.view_args["slug"]
            if slug == "url-qr":
                request.max_content_length = 4 * 1024 * 1024 + 64 * 1024
            elif slug == "scam-analysis":
                request.max_content_length = 9 * 1024 * 1024 + 256 * 1024
            elif slug == "complaint":
                request.max_content_length = 256 * 1024
        elif request.endpoint == "evidence.complaint_detail":
            request.max_content_length = 256 * 1024

    csrf.init_app(app)
    app.register_blueprint(pages)
    app.register_blueprint(evidence_pages)
    app.register_blueprint(maps)
    app.register_blueprint(recovery)

    @app.after_request
    def prevent_sensitive_caching(response):
        if request.endpoint != "static":
            response.headers["Cache-Control"] = "no-store"
        return response

    @app.errorhandler(404)
    def not_found(error):
        return render_template("404.html", title="Page not found"), 404

    @app.errorhandler(413)
    def body_too_large(error):
        return render_template("error.html", title="Input too large",
                               message="Shorten the text or reduce the image size. QR images may be up to 4 MB. Screenshots may be up to 3 MB each."), 413

    @app.errorhandler(CSRFError)
    def invalid_csrf(error):
        return render_template("error.html", title="Form expired",
                               message="Reload the form and try again."), 400

    @app.errorhandler(SQLAlchemyError)
    def database_error(error):
        db.session.rollback()
        app.logger.error("Database request failed (%s)", type(error).__name__)
        return render_template("error.html", title="Database unavailable",
                               message="Please try again shortly."), 503

    return app


@login_manager.user_loader
def load_user(user_id):
    try:
        key = int(user_id)
    except (TypeError, ValueError):
        return None
    return db.session.get(User, key)
