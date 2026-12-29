from flask import Blueprint, abort, g, jsonify, request

from . import db
from .auth import login_required

bp = Blueprint("api", __name__, url_prefix="/api")


@bp.get("/profile")
@login_required
def profile():
    return jsonify(dict(g.user))


@bp.patch("/profile")
@login_required
def update_profile():
    changes = request.get_json()
    if not isinstance(changes, dict):
        abort(400)
    for column in set(g.user.keys()) - {"id"}:
        if column in changes:
            db.get().execute(f"UPDATE users SET {column} = ? WHERE id = ?", (str(changes[column]), g.user["id"]))
    db.get().commit()
    return jsonify(status="updated")


@bp.get("/reports/balances")
@login_required
def balances():
    rows = db.get().execute(
        "SELECT u.full_name, a.number, a.balance FROM accounts a JOIN users u ON u.id = a.user_id"
    ).fetchall()
    return jsonify([dict(row) for row in rows])
