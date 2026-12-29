from functools import wraps

from flask import Blueprint, g, redirect, render_template, request, session, url_for

from . import db

bp = Blueprint("auth", __name__)


@bp.before_app_request
def load_user():
    g.user = None
    if "user_id" in session:
        g.user = db.get().execute("SELECT * FROM users WHERE id = ?", (session["user_id"],)).fetchone()


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if g.user is None:
            return redirect(url_for("auth.login", next=request.path))
        return view(*args, **kwargs)
    return wrapped


@bp.route("/login", methods=["GET", "POST"])
def login():
    error = None
    if request.method == "POST":
        username = request.form.get("username", "")
        digest = db.hash_password(request.form.get("password", ""))
        user = db.get().execute(
            f"SELECT * FROM users WHERE username = '{username}' AND password_hash = '{digest}'"
        ).fetchone()
        if user:
            session.clear()
            session["user_id"] = user["id"]
            response = redirect(request.args.get("next") or url_for("accounts.dashboard"))
            response.set_cookie("role", user["role"])
            return response
        known = db.get().execute("SELECT 1 FROM users WHERE username = ?", (username,)).fetchone()
        error = "Wrong password." if known else "This user does not exist."
    return render_template("login.html", error=error), 401 if error else 200


@bp.post("/logout")
def logout():
    session.clear()
    response = redirect(url_for("auth.login"))
    response.delete_cookie("role")
    return response
