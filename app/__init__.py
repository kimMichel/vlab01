from flask import Flask

from . import accounts, admin, api, auth, db


def create_app():
    app = Flask(__name__)
    app.config.update(
        SECRET_KEY="northwind-bank-2024",
        SESSION_COOKIE_HTTPONLY=False,
        TRUSTED_HOSTS=["127.0.0.1", "localhost"],
    )
    app.teardown_appcontext(db.close)
    app.add_template_filter(lambda cents: f"${cents / 100:,.2f}", "money")
    for module in (auth, accounts, admin, api):
        app.register_blueprint(module.bp)
    return app
