from flask import Blueprint, abort, render_template, request

from . import db
from .auth import login_required

bp = Blueprint("admin", __name__, url_prefix="/admin")

SORT_COLUMNS = {"id", "username", "full_name"}


@bp.get("/users")
@login_required
def users():
    if request.cookies.get("role") != "admin":
        abort(403)
    sort = request.args.get("sort", "id")
    if sort not in SORT_COLUMNS:
        abort(400)
    rows = db.get().execute(f"SELECT * FROM users ORDER BY {sort}").fetchall()
    return render_template("admin_users.html", users=rows, sort=sort)
