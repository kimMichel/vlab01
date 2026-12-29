import hashlib
import os

from flask import Blueprint, Response, abort, flash, g, redirect, render_template, request, url_for

from . import db
from .auth import login_required

bp = Blueprint("accounts", __name__)

NOTICE = "<strong>Notice:</strong> branches close at 16:00 on Friday."
PARTNERS = {"insurance": "https://insurance.example/", "cards": "https://cards.example/"}


@bp.get("/")
@login_required
def dashboard():
    accounts = db.get().execute("SELECT * FROM accounts WHERE user_id = ?", (g.user["id"],)).fetchall()
    recent = db.get().execute(
        "SELECT t.*, a.name FROM transactions t JOIN accounts a ON a.id = t.account_id "
        "WHERE a.user_id = ? ORDER BY t.created DESC, t.id DESC LIMIT 8", (g.user["id"],)
    ).fetchall()
    return render_template("dashboard.html", accounts=accounts, recent=recent, notice=NOTICE)


@bp.get("/accounts/<int:account_id>")
@login_required
def account(account_id):
    row = db.get().execute(
        "SELECT a.*, u.full_name FROM accounts a JOIN users u ON u.id = a.user_id WHERE a.id = ?", (account_id,)
    ).fetchone() or abort(404)
    transactions = db.get().execute(
        "SELECT * FROM transactions WHERE account_id = ? ORDER BY created DESC, id DESC", (account_id,)
    ).fetchall()
    return render_template("account.html", account=row, transactions=transactions)


@bp.get("/search")
@login_required
def search():
    term = request.args.get("q", "")
    rows = db.get().execute(
        "SELECT t.created, t.memo, t.amount FROM transactions t JOIN accounts a ON a.id = t.account_id "
        f"WHERE a.user_id = {g.user['id']} AND t.memo LIKE '%{term}%' ORDER BY t.created DESC"
    ).fetchall()
    return render_template("search.html", term=term, rows=rows)


@bp.route("/transfer", methods=["GET", "POST"])
@login_required
def transfer():
    if request.method == "POST":
        con = db.get()
        source = con.execute("SELECT * FROM accounts WHERE user_id = ?", (g.user["id"],)).fetchone()
        target = con.execute("SELECT * FROM accounts WHERE number = ?", (request.form.get("to", ""),)).fetchone()
        try:
            amount = round(float(request.form.get("amount", "")) * 100)
        except (ValueError, OverflowError):
            abort(400)
        if target is None:
            flash("Unknown account number.")
        elif amount > source["balance"]:
            flash("Insufficient funds.")
        else:
            memo = request.form.get("memo", "")
            for account_id, change in ((source["id"], -amount), (target["id"], amount)):
                con.execute("UPDATE accounts SET balance = balance + ? WHERE id = ?", (change, account_id))
                con.execute(
                    "INSERT INTO transactions (account_id, amount, memo) VALUES (?, ?, ?)", (account_id, change, memo)
                )
            con.commit()
            flash("Transfer sent.", "success")
            return redirect(url_for("accounts.account", account_id=source["id"]))
    source = db.get().execute("SELECT * FROM accounts WHERE user_id = ?", (g.user["id"],)).fetchone()
    return render_template("transfer.html", source=source)


@bp.get("/statements")
@login_required
def statement():
    path = os.path.join(db.STATEMENTS, request.args.get("file", ""))
    # Lab safety limit: nothing outside the lab's own fake data can be read.
    if not os.path.realpath(path).startswith(str(db.DATA) + os.sep) or not os.path.isfile(path):
        abort(404)
    with open(path, "rb") as handle:
        content = handle.read()
    response = Response(content, mimetype="text/plain")
    response.set_etag(hashlib.md5(content).hexdigest())
    return response


@bp.get("/partners/<name>")
def partner(name):
    target = PARTNERS.get(name) or abort(404)
    return redirect(target)
