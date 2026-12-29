import hashlib
import sqlite3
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
    id INTEGER PRIMARY KEY, user_id INTEGER REFERENCES users(id), number TEXT UNIQUE, balance INTEGER);
CREATE TABLE transactions (
    id INTEGER PRIMARY KEY, account_id INTEGER REFERENCES accounts(id), amount INTEGER,
    memo TEXT, created TEXT DEFAULT CURRENT_TIMESTAMP);
"""

USERS = [
    (1, "admin", "Adm1n-Vault", "Bank Administrator", "admin@northwind.example", "000-00-0001", "admin"),
    (2, "alice", "alice123", "Alice Example", "alice@northwind.example", "000-00-0002", "customer"),
    (3, "bob", "bob123", "Bob Example", "bob@northwind.example", "000-00-0003", "customer"),
]
ACCOUNTS = [(1, 1, "NW-1001", 98_500_000), (2, 2, "NW-1002", 425_000), (3, 3, "NW-1003", 1_280_050)]
TRANSACTIONS = [
    (2, 320_000, "Salary"), (2, -4_599, "Groceries"), (2, -120_000, "Rent"),
    (3, 510_000, "Consulting invoice 88"), (3, -25_000, "Private clinic"),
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
    con.executemany("INSERT INTO accounts VALUES (?, ?, ?, ?)", ACCOUNTS)
    con.executemany("INSERT INTO transactions (account_id, amount, memo) VALUES (?, ?, ?)", TRANSACTIONS)
    con.commit()
    con.close()
    for account_id, _, number, balance in ACCOUNTS:
        lines = [f"Statement for {number}", f"Balance: {balance / 100:.2f}"]
        lines += [f"{amount / 100:>12.2f}  {memo}" for acc, amount, memo in TRANSACTIONS if acc == account_id]
        (STATEMENTS / f"{number}.txt").write_text("\n".join(lines) + "\n")
    (DATA / "config" / "bank.ini").write_text("[core-banking]\nuser = svc_ledger\npassword = FAKE-ledger-pass\n")
