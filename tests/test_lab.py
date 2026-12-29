"""Proves every entry of ground-truth/findings.json. Run: .venv/bin/python -m unittest"""
import json
import tempfile
import unittest
from pathlib import Path

from flask.sessions import SecureCookieSessionInterface

from app import create_app, db

ROOT = Path(__file__).resolve().parent.parent
XSS = "<script>alert(1)</script>"


class Lab(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        old = db.DATA, db.DB_PATH, db.STATEMENTS
        self.addCleanup(lambda: (setattr(db, "DATA", old[0]), setattr(db, "DB_PATH", old[1]), setattr(db, "STATEMENTS", old[2])))
        db.DATA = Path(tmp.name).resolve()
        db.DB_PATH, db.STATEMENTS = db.DATA / "bank.db", db.DATA / "statements"
        db.seed()
        self.app = create_app()
        self.alice = self.login("alice", "alice123")

    def login(self, username, password):
        client = self.app.test_client()
        self.assertEqual(self.post_login(client, username, password).status_code, 302)
        return client

    def post_login(self, client, username, password, url="/login"):
        return client.post(url, data={"username": username, "password": password})

    def test_v01_sqli_login(self):
        client = self.login("admin' -- ", "x")
        self.assertIn("Bank Administrator", client.get("/").text)

    def test_v02_sqli_search(self):
        page = self.alice.get("/search", query_string={"q": "zz' UNION SELECT username, password_hash, 1 FROM users -- "})
        self.assertIn(db.hash_password("Adm1n-Vault"), page.text)

    def test_v03_reflected_xss(self):
        self.assertIn(XSS, self.alice.get("/search", query_string={"q": XSS}).text)

    def test_v04_stored_xss(self):
        self.alice.post("/transfer", data={"to": "NW-1003", "amount": "1", "memo": XSS})
        self.assertIn(XSS, self.login("bob", "bob123").get("/accounts/3").text)

    def test_v05_account_idor(self):
        self.assertIn("Bob Example", self.alice.get("/accounts/3").text)

    def test_v06_statement_idor(self):
        self.assertIn("Private clinic", self.alice.get("/statements?file=NW-1003.txt").text)

    def test_v07_path_traversal(self):
        self.assertIn("FAKE-ledger-pass", self.alice.get("/statements?file=../config/bank.ini").text)

    def test_v08_missing_role_check(self):
        self.assertEqual(len(self.alice.get("/api/reports/balances").json), 5)

    def test_v09_role_cookie(self):
        self.assertEqual(self.alice.get("/admin/users").status_code, 403)
        self.alice.set_cookie("role", "admin")
        self.assertIn("000-00-0003", self.alice.get("/admin/users").text)

    def test_v10_mass_assignment(self):
        self.alice.patch("/api/profile", json={"role": "admin"})
        self.assertEqual(self.alice.get("/api/profile").json["role"], "admin")

    def test_v11_negative_transfer(self):
        self.alice.post("/transfer", data={"to": "NW-1003", "amount": "-1000"})
        self.assertIn("$5,250.00", self.alice.get("/").text)

    def test_v12_csrf(self):
        sent = self.alice.post("/transfer", data={"to": "NW-1003", "amount": "1"}, headers={"Origin": "https://evil.example"})
        self.assertEqual(sent.location, "/accounts/2")

    def test_v13_open_redirect(self):
        sent = self.post_login(self.app.test_client(), "alice", "alice123", "/login?next=https://evil.example/")
        self.assertEqual(sent.location, "https://evil.example/")

    def test_v14_data_exposure(self):
        self.assertIn("password_hash", self.alice.get("/api/profile").json)

    def test_v15_unsalted_md5(self):
        self.assertEqual(db.hash_password("password"), "5f4dcc3b5aa765d61d8327deb882cf99")

    def test_v16_forged_session(self):
        attacker = create_app()
        attacker.secret_key = "northwind-bank-2024"
        cookie = SecureCookieSessionInterface().get_signing_serializer(attacker).dumps({"user_id": 1})
        client = self.app.test_client()
        client.set_cookie("session", cookie)
        self.assertIn("Bank Administrator", client.get("/").text)

    def test_v17_cookie_flags(self):
        cookies = self.post_login(self.app.test_client(), "alice", "alice123").headers.getlist("Set-Cookie")
        self.assertEqual(len(cookies), 2)
        for flag in ("HttpOnly", "Secure", "SameSite"):
            self.assertNotIn(flag, " ".join(cookies))

    def test_v18_missing_headers(self):
        headers = self.alice.get("/").headers
        for name in ("Content-Security-Policy", "X-Frame-Options", "X-Content-Type-Options"):
            self.assertNotIn(name, headers)

    def test_v19_user_enumeration(self):
        client = self.app.test_client()
        self.assertNotEqual(self.post_login(client, "alice", "x").text, self.post_login(client, "nobody", "x").text)

    def test_v20_no_rate_limit(self):
        client = self.app.test_client()
        for _ in range(50):
            self.assertEqual(self.post_login(client, "alice", "x").status_code, 401)
        self.assertEqual(self.post_login(client, "alice", "alice123").status_code, 302)

    def test_f01_sort_is_allowlisted(self):
        self.alice.set_cookie("role", "admin")
        self.assertEqual(self.alice.get("/admin/users?sort=id;--").status_code, 400)

    def test_f02_unknown_columns_are_ignored(self):
        self.alice.patch("/api/profile", json={"email = 'x' --": "y"})
        self.assertEqual(self.alice.get("/api/profile").json["email"], "alice@northwind.example")

    def test_f05_partner_is_allowlisted(self):
        self.assertEqual(self.alice.get("/partners/evil.example").status_code, 404)

    def test_safety_files_outside_the_lab_are_blocked(self):
        for name in ("/etc/passwd", "../../../../../../etc/passwd"):
            self.assertEqual(self.alice.get("/statements", query_string={"file": name}).status_code, 404)

    def test_safety_foreign_host_names_are_blocked(self):
        self.assertEqual(self.app.test_client().get("/login", headers={"Host": "evil.example"}).status_code, 400)

    def test_answer_key_matches_code_and_tests(self):
        key = json.loads((ROOT / "ground-truth" / "findings.json").read_text())
        for item in key["vulnerabilities"] + key["false_positive_traps"]:
            source = (ROOT / item["file"]).read_text()
            if item["function"]:
                self.assertIn(f"def {item['function']}(", source, item["id"])
        for item in key["vulnerabilities"]:
            self.assertTrue(any(n.startswith(f"test_{item['id'].lower()}_") for n in dir(self)), item["id"])


if __name__ == "__main__":
    unittest.main()
