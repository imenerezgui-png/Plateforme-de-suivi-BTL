import functools

from flask import (
    Blueprint,
    flash,
    g,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from werkzeug.security import check_password_hash, generate_password_hash

from .db import get_db
from .i18n import TRANSLATIONS

bp = Blueprint("auth", __name__)


def _t(key):
    lang = session.get("lang", "fr")
    return TRANSLATIONS.get(key, {}).get(lang, key)


@bp.before_app_request
def load_user():
    user_id = session.get("user_id")
    g.user = (
        get_db().execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
        if user_id
        else None
    )


def login_required(view):
    @functools.wraps(view)
    def wrapped(**kwargs):
        if g.user is None:
            flash(_t("login_required"), "error")
            return redirect(url_for("auth.login"))
        return view(**kwargs)

    return wrapped


def agent_required(view):
    @functools.wraps(view)
    def wrapped(**kwargs):
        if g.user is None:
            flash(_t("login_required"), "error")
            return redirect(url_for("auth.login"))
        if g.user["role"] != "agent":
            flash(_t("agent_only"), "error")
            return redirect(url_for("projects.dashboard"))
        return view(**kwargs)

    return wrapped


@bp.route("/login", methods=("GET", "POST"))
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        user = (
            get_db()
            .execute("SELECT * FROM users WHERE username = ?", (username,))
            .fetchone()
        )
        if user and check_password_hash(user["password_hash"], password):
            session.clear()
            session["user_id"] = user["id"]
            return redirect(url_for("projects.dashboard"))
        flash(_t("bad_credentials"), "error")
    return render_template("login.html")


@bp.route("/register", methods=("GET", "POST"))
def register():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        display_name = request.form.get("display_name", "").strip()
        role = request.form.get("role", "client")
        if role not in ("agent", "client"):
            role = "client"
        if not username or not password or not display_name:
            flash(_t("fields_required"), "error")
        else:
            db = get_db()
            try:
                db.execute(
                    "INSERT INTO users (username, password_hash, display_name, role)"
                    " VALUES (?, ?, ?, ?)",
                    (username, generate_password_hash(password), display_name, role),
                )
                db.commit()
                flash(_t("account_created"), "success")
                return redirect(url_for("auth.login"))
            except Exception:
                flash(_t("username_taken"), "error")
    return render_template("register.html")


@bp.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("auth.login"))
