import os
import uuid
from datetime import date

from flask import (
    Blueprint,
    abort,
    current_app,
    flash,
    g,
    redirect,
    render_template,
    request,
    send_file,
    send_from_directory,
    session,
    url_for,
)
from werkzeug.utils import secure_filename

from .auth import agent_required, login_required
from .db import get_db
from .i18n import STATUSES, TRANSLATIONS
from .report import build_report

bp = Blueprint("projects", __name__)

ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".gif"}


def _t(key):
    lang = session.get("lang", "fr")
    return TRANSLATIONS.get(key, {}).get(lang, key)


def _get_project(project_id):
    project = (
        get_db()
        .execute("SELECT * FROM projects WHERE id = ?", (project_id,))
        .fetchone()
    )
    if project is None:
        abort(404)
    return project


def _get_photos(project_id):
    return (
        get_db()
        .execute(
            "SELECT p.*, u.display_name AS uploader FROM photos p"
            " LEFT JOIN users u ON u.id = p.uploaded_by"
            " WHERE p.project_id = ? ORDER BY p.taken_at, p.id",
            (project_id,),
        )
        .fetchall()
    )


@bp.route("/")
@login_required
def dashboard():
    projects = (
        get_db()
        .execute(
            "SELECT p.*, COUNT(ph.id) AS photo_count,"
            " COUNT(DISTINCT ph.location) AS location_count"
            " FROM projects p LEFT JOIN photos ph ON ph.project_id = p.id"
            " GROUP BY p.id"
            " ORDER BY CASE WHEN p.priority IS NULL THEN 1 ELSE 0 END,"
            " p.priority, p.created_at DESC"
        )
        .fetchall()
    )
    return render_template("dashboard.html", projects=projects)


@bp.route("/projects/new", methods=("GET", "POST"))
@agent_required
def new_project():
    if request.method == "POST":
        form = _project_form()
        if form is None:
            flash(_t("name_required"), "error")
        else:
            db = get_db()
            cur = db.execute(
                "INSERT INTO projects (name, priority, task, briefing_date,"
                " debriefing_date, deadline, status, remarks_3sg, created_by)"
                " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (*form, g.user["id"]),
            )
            db.commit()
            flash(_t("project_saved"), "success")
            return redirect(url_for("projects.detail", project_id=cur.lastrowid))
    return render_template("project_form.html", project=None)


@bp.route("/projects/<int:project_id>/edit", methods=("GET", "POST"))
@agent_required
def edit_project(project_id):
    project = _get_project(project_id)
    if request.method == "POST":
        form = _project_form()
        if form is None:
            flash(_t("name_required"), "error")
        else:
            db = get_db()
            db.execute(
                "UPDATE projects SET name = ?, priority = ?, task = ?,"
                " briefing_date = ?, debriefing_date = ?, deadline = ?,"
                " status = ?, remarks_3sg = ? WHERE id = ?",
                (*form, project_id),
            )
            db.commit()
            flash(_t("project_saved"), "success")
            return redirect(url_for("projects.detail", project_id=project_id))
    return render_template("project_form.html", project=project)


def _project_form():
    name = request.form.get("name", "").strip()
    if not name:
        return None
    priority = request.form.get("priority", "").strip()
    priority = int(priority) if priority.isdigit() else None
    status = request.form.get("status", "a_venir")
    if status not in STATUSES:
        status = "a_venir"
    return (
        name,
        priority,
        request.form.get("task", "").strip(),
        request.form.get("briefing_date", "").strip(),
        request.form.get("debriefing_date", "").strip(),
        request.form.get("deadline", "").strip(),
        status,
        request.form.get("remarks_3sg", "").strip(),
    )


@bp.route("/projects/<int:project_id>")
@login_required
def detail(project_id):
    project = _get_project(project_id)
    photos = _get_photos(project_id)
    locations = []
    for photo in photos:
        if photo["location"] not in locations:
            locations.append(photo["location"])
    return render_template(
        "project_detail.html",
        project=project,
        photos=photos,
        locations=locations,
        today=date.today().isoformat(),
    )


@bp.route("/projects/<int:project_id>/remarks", methods=("POST",))
@login_required
def client_remarks(project_id):
    _get_project(project_id)
    db = get_db()
    db.execute(
        "UPDATE projects SET remarks_client = ? WHERE id = ?",
        (request.form.get("remarks_client", "").strip(), project_id),
    )
    db.commit()
    flash(_t("remarks_saved"), "success")
    return redirect(url_for("projects.detail", project_id=project_id))


@bp.route("/projects/<int:project_id>/photos", methods=("POST",))
@agent_required
def upload_photos(project_id):
    _get_project(project_id)
    location = request.form.get("location", "").strip()
    taken_at = request.form.get("taken_at", "").strip()
    files = [f for f in request.files.getlist("photos") if f and f.filename]
    if not location or not taken_at or not files:
        flash(_t("location_required"), "error")
        return redirect(url_for("projects.detail", project_id=project_id))

    folder = os.path.join(current_app.config["UPLOAD_FOLDER"], str(project_id))
    os.makedirs(folder, exist_ok=True)
    db = get_db()
    saved = 0
    for file in files:
        ext = os.path.splitext(secure_filename(file.filename))[1].lower()
        if ext not in ALLOWED_EXTENSIONS:
            flash(_t("invalid_photo"), "error")
            continue
        filename = f"{uuid.uuid4().hex}{ext}"
        file.save(os.path.join(folder, filename))
        db.execute(
            "INSERT INTO photos (project_id, filename, location, taken_at,"
            " uploaded_by) VALUES (?, ?, ?, ?, ?)",
            (project_id, filename, location, taken_at, g.user["id"]),
        )
        saved += 1
    db.commit()
    if saved:
        flash(_t("photos_uploaded"), "success")
    return redirect(url_for("projects.detail", project_id=project_id))


@bp.route("/projects/<int:project_id>/photos/<int:photo_id>/delete", methods=("POST",))
@agent_required
def delete_photo(project_id, photo_id):
    db = get_db()
    photo = db.execute(
        "SELECT * FROM photos WHERE id = ? AND project_id = ?",
        (photo_id, project_id),
    ).fetchone()
    if photo is None:
        abort(404)
    path = os.path.join(
        current_app.config["UPLOAD_FOLDER"], str(project_id), photo["filename"]
    )
    if os.path.exists(path):
        os.remove(path)
    db.execute("DELETE FROM photos WHERE id = ?", (photo_id,))
    db.commit()
    flash(_t("photo_deleted"), "success")
    return redirect(url_for("projects.detail", project_id=project_id))


@bp.route("/uploads/<int:project_id>/<path:filename>")
@login_required
def uploaded_file(project_id, filename):
    return send_from_directory(
        os.path.join(current_app.config["UPLOAD_FOLDER"], str(project_id)), filename
    )


@bp.route("/projects/<int:project_id>/end", methods=("POST",))
@agent_required
def end_project(project_id):
    _get_project(project_id)
    db = get_db()
    db.execute(
        "UPDATE projects SET ended_at = datetime('now'), status = 'termine'"
        " WHERE id = ?",
        (project_id,),
    )
    db.commit()
    flash(_t("project_ended"), "success")
    return redirect(url_for("projects.detail", project_id=project_id))


@bp.route("/projects/<int:project_id>/reopen", methods=("POST",))
@agent_required
def reopen_project(project_id):
    _get_project(project_id)
    db = get_db()
    db.execute(
        "UPDATE projects SET ended_at = NULL, status = 'en_cours' WHERE id = ?",
        (project_id,),
    )
    db.commit()
    flash(_t("project_reopened"), "success")
    return redirect(url_for("projects.detail", project_id=project_id))


@bp.route("/projects/<int:project_id>/delete", methods=("POST",))
@agent_required
def delete_project(project_id):
    _get_project(project_id)
    db = get_db()
    db.execute("DELETE FROM projects WHERE id = ?", (project_id,))
    db.commit()
    folder = os.path.join(current_app.config["UPLOAD_FOLDER"], str(project_id))
    if os.path.isdir(folder):
        for name in os.listdir(folder):
            os.remove(os.path.join(folder, name))
        os.rmdir(folder)
    flash(_t("project_deleted"), "success")
    return redirect(url_for("projects.dashboard"))


@bp.route("/projects/<int:project_id>/report")
@login_required
def download_report(project_id):
    project = _get_project(project_id)
    if not project["ended_at"]:
        flash(_t("not_ended_yet"), "error")
        return redirect(url_for("projects.detail", project_id=project_id))
    photos = _get_photos(project_id)
    logo = os.path.join(current_app.static_folder, "img", "3sg_logo.png")
    uploads = os.path.join(current_app.config["UPLOAD_FOLDER"], str(project_id))
    lang = session.get("lang", "fr")
    stream = build_report(project, photos, uploads, logo, lang)
    safe_name = secure_filename(project["name"]) or f"projet_{project_id}"
    return send_file(
        stream,
        as_attachment=True,
        download_name=f"Rapport {safe_name}.pptx",
        mimetype=(
            "application/vnd.openxmlformats-officedocument"
            ".presentationml.presentation"
        ),
    )
