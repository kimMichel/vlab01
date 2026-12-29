import hashlib
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path

from flask import g

DATA = Path(__file__).resolve().parent.parent / "data"
DB_PATH = DATA / "bank.db"
STATEMENTS = DATA / "statements"

SCHEMA = """
CREATE TABLE users (
    id INTEGER PRIMARY KEY, username TEXT UNIQUE, password_hash TEXT, full_name TEXT,
    email TEXT, tax_id TEXT, role TEXT DEFAULT 'customer');
CREATE TABLE accounts (
    id INTEGER PRIMARY KEY, user_id INTEGER REFERENCES users(id), number TEXT UNIQUE, balance INTEGER,
    name TEXT);
CREATE TABLE transactions (
    id INTEGER PRIMARY KEY, account_id INTEGER REFERENCES accounts(id), amount INTEGER,
    memo TEXT, created TEXT DEFAULT CURRENT_TIMESTAMP);
"""

USERS = [
    (1, "admin", "Adm1n-Vault", "Bank Administrator", "admin@northwind.example", "000-00-0001", "admin"),
    (2, "alice", "alice123", "Alice Example", "alice@northwind.example", "000-00-0002", "customer"),
    (3, "bob", "bob123", "Bob Example", "bob@northwind.example", "000-00-0003", "customer"),
]
ACCOUNTS = [
    (1, 1, "NW-1001", 98_500_000, "Operations"),
    (2, 2, "NW-1002", 425_000, "Everyday account"),
    (3, 3, "NW-1003", 1_280_050, "Everyday account"),
    (4, 2, "NW-2002", 1_864_020, "Savings"),
    (5, 3, "NW-2003", 5_210_000, "Savings"),
]
# account id, days before today, amount in cents, memo
TRANSACTIONS = [
    (1, 40, 25_000_000, "Quarterly liquidity transfer"), (1, 9, -1_850_000, "Branch refurbishment"),
    (2, 58, 320_000, "Salary, Brightwater Studio"), (2, 57, -120_000, "Rent"), (2, 55, -30_000, "To savings"),
    (2, 51, -8_745, "Greenleaf Market"), (2, 46, -5_290, "City Power & Light"), (2, 41, -1_499, "Streamly"),
    (2, 36, -6_410, "Greenleaf Market"), (2, 33, -2_250, "Harbor Cafe"),
    (2, 28, 320_000, "Salary, Brightwater Studio"), (2, 27, -120_000, "Rent"), (2, 25, -30_000, "To savings"),
    (2, 20, -9_318, "Greenleaf Market"), (2, 16, -5_474, "City Power & Light"), (2, 11, -1_499, "Streamly"),
    (2, 8, -18_900, "Coastline Rail"), (2, 4, -7_265, "Greenleaf Market"), (2, 2, 4_500, "Bob, dinner split"),
    (2, 1, -1_375, "Harbor Cafe"),
    (3, 52, 510_000, "Consulting invoice 87"), (3, 45, -98_000, "Rent"), (3, 38, -25_000, "Private clinic"),
    (3, 22, 510_000, "Consulting invoice 88"), (3, 15, -98_000, "Rent"), (3, 6, -25_000, "Private clinic"),
    (3, 2, -4_500, "Alice, dinner split"),
    (4, 55, 30_000, "From everyday account"), (4, 30, 3_104, "Interest"), (4, 25, 30_000, "From everyday account"),
    (5, 30, 8_683, "Interest"),
]


def hash_password(password):
    return hashlib.md5(password.encode()).hexdigest()


def get():
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
    return g.db


def close(_error=None):
    if "db" in g:
        g.pop("db").close()


def seed():
    """Recreate all lab data. Every person, number and credential here is fake."""
    STATEMENTS.mkdir(parents=True, exist_ok=True)
    (DATA / "config").mkdir(exist_ok=True)
    DB_PATH.unlink(missing_ok=True)
    con = sqlite3.connect(DB_PATH)
    con.executescript(SCHEMA)
    con.executemany(
        "INSERT INTO users VALUES (?, ?, ?, ?, ?, ?, ?)",
        [(i, u, hash_password(p), *rest) for i, u, p, *rest in USERS],
    )
    con.executemany("INSERT INTO accounts VALUES (?, ?, ?, ?, ?)", ACCOUNTS)
    now = datetime.now().replace(microsecond=0)
    transactions = [(acc, amount, memo, str(now - timedelta(days=days))) for acc, days, amount, memo in TRANSACTIONS]
    con.executemany(
        "INSERT INTO transactions (account_id, amount, memo, created) VALUES (?, ?, ?, ?)",
        sorted(transactions, key=lambda row: row[3]),
    )
    con.commit()
    con.close()
    for account_id, _, number, balance, name in ACCOUNTS:
        lines = ["NORTHWIND BANK", f"Statement: {name} {number}", f"Balance: {balance / 100:,.2f}", ""]
        lines += [
            f"{created[:10]}  {amount / 100:>12,.2f}  {memo}"
            for acc, amount, memo, created in transactions if acc == account_id
        ]
        (STATEMENTS / f"{number}.txt").write_text("\n".join(lines) + "\n")
    (DATA / "config" / "bank.ini").write_text("[core-banking]\nuser = svc_ledger\npassword = FAKE-ledger-pass\n")
