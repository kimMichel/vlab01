from datetime import datetime

from flask import Flask, render_template

from . import accounts, admin, api, auth, db


def money(cents):
    return f"{'-' if cents < 0 else ''}${abs(cents) / 100:,.2f}"


def day(created):
    try:
        return datetime.fromisoformat(created).strftime("%b %d, %Y")
    except (TypeError, ValueError):
        return created


def error_page(error):
    return render_template("error.html", code=error.code), error.code


def create_app():
    app = Flask(__name__)
    app.config.update(
        SECRET_KEY="northwind-bank-2024",
        SESSION_COOKIE_HTTPONLY=False,
        TRUSTED_HOSTS=["127.0.0.1", "localhost"],
    )
    app.teardown_appcontext(db.close)
    app.add_template_filter(money)
    app.add_template_filter(day)
    app.register_error_handler(403, error_page)
    app.register_error_handler(404, error_page)
    for module in (auth, accounts, admin, api):
        app.register_blueprint(module.bp)
    return app
