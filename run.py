"""Start the lab on this computer only. Usage: python run.py [--reset]"""
import sys

from app import create_app
from app.db import DB_PATH, seed

if __name__ == "__main__":
    if "--reset" in sys.argv or not DB_PATH.exists():
        seed()
    # The host is fixed on purpose: this app must never be reachable from a network.
    create_app().run(host="127.0.0.1", port=5001, debug=False)
