import os
import secrets

from flask import Flask, g, redirect, request, session, url_for

from . import db as database
from .i18n import TRANSLATIONS, STATUSES

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _secret_key():
    # Priority: env var, then a persistent generated key next to the app.
    key = os.environ.get("SECRET_KEY")
    if key:
        return key
    path = os.path.join(BASE_DIR, ".secret_key")
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            return f.read().strip()
    key = secrets.token_hex(32)
    with open(path, "w", encoding="utf-8") as f:
        f.write(key)
    return key


def create_app():
    app = Flask(
        __name__,
        template_folder=os.path.join(BASE_DIR, "templates"),
        static_folder=os.path.join(BASE_DIR, "static"),
    )
    app.config["SECRET_KEY"] = _secret_key()
    app.config["DATABASE"] = os.path.join(BASE_DIR, "suivi_btl.sqlite")
    app.config["UPLOAD_FOLDER"] = os.path.join(BASE_DIR, "uploads")
    app.config["MAX_CONTENT_LENGTH"] = 32 * 1024 * 1024  # 32 MB

    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

    database.init_app(app)

    from .auth import bp as auth_bp
    from .projects import bp as projects_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(projects_bp)

    @app.route("/lang/<code>")
    def set_language(code):
        if code in ("fr", "en"):
            session["lang"] = code
        return redirect(request.referrer or url_for("projects.dashboard"))

    @app.context_processor
    def inject_globals():
        lang = session.get("lang", "fr")

        def t(key):
            return TRANSLATIONS.get(key, {}).get(lang, key)

        return {
            "t": t,
            "lang": lang,
            "statuses": STATUSES,
            "current_user": g.get("user"),
        }

    return app
