"""Run:  python -m unittest"""
import json
import os
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

_tmp = tempfile.TemporaryDirectory()
os.environ["COUNTER_DB"] = str(Path(_tmp.name) / "test.db")

import app
import auth
import data


class Cleaning(unittest.TestCase):
    def test_towns_and_dates(self):
        self.assertEqual(data.clean_town("mdu"), "Madurai")
        self.assertEqual(data.clean_town("KARUR"), "Karur")
        for raw in ("2022-03-20", "20/03/2022", "20-Mar-22"):
            self.assertEqual(data.parse_date(raw).isoformat(), "2022-03-20")

    def test_phone_and_credit(self):
        self.assertEqual(data.clean_phone("+91 88889 93434"), "8888993434")
        self.assertEqual(data.clean_phone("0"), "")
        self.assertEqual(data.clean_credit("30 days"), "30 days")
        self.assertEqual(data.clean_credit("COD"), "Cash on delivery")

    def test_sea_points(self):
        self.assertTrue(data.in_sea(13.07667, 80.33))
        self.assertFalse(data.in_sea(13.08, 80.27))   # central Chennai
        self.assertFalse(data.in_sea(9.92, 78.12))    # Madurai

    def test_segments(self):
        self.assertEqual(data.classify([5, 5, 5, 5, 0, 0])[0], "quiet")
        self.assertEqual(data.classify([10, 10, 10, 10, 10, 3])[0], "dropping")
        self.assertEqual(data.classify([0] * 6)[0], "never")

    def test_every_outlet_has_a_bdm_and_short_checklist(self):
        for o in app.DATA["outlets"].values():
            self.assertIsNotNone(o["bdm"], o["raw"]["Town"])
            self.assertLessEqual(len(app.CHECKLISTS[o["type"]]), 5)


class Visits(unittest.TestCase):
    def setUp(self):
        self.conn = app.db()
        self.outlet = next(o for o in app.DATA["outlets"].values() if o["phone"])
        self.visit = {"outlet": self.outlet["code"], "bdm": self.outlet["bdm"],
                      "checks": ["Fine"] * 5, "blocker": "Margin", "action": "Share scheme"}

    def tearDown(self):
        self.conn.close()

    def send(self):
        app.issue_code(self.outlet["code"], self.outlet["bdm"], self.conn)
        return app.owner_view(self.outlet["code"], self.conn)["pending"]["code"]

    def test_needs_code_or_reason(self):
        with self.assertRaises(ValueError):
            app.save_visit(self.visit, self.conn)

    def test_wrong_then_right_code(self):
        code = self.send()
        wrong = "0000" if code != "0000" else "1111"
        with self.assertRaises(ValueError):
            app.save_visit({**self.visit, "code": wrong}, self.conn)
        self.assertTrue(app.save_visit({**self.visit, "code": code}, self.conn)["confirmed"])

    def test_bdm_is_never_given_the_code(self):
        result = app.issue_code(self.outlet["code"], self.outlet["bdm"], self.conn)
        self.assertEqual(result, {"sent": True})

    def test_reason_saves_as_unconfirmed(self):
        result = app.save_visit({**self.visit, "noCodeReason": "Owner not available"}, self.conn)
        self.assertFalse(result["confirmed"])


class Access(unittest.TestCase):
    """Real requests against a running server."""

    @classmethod
    def setUpClass(cls):
        app.Handler.log_message = lambda *args: None
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), app.Handler)
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def call(self, path, token="", body=None):
        request = urllib.request.Request(
            f"http://127.0.0.1:{self.server.server_port}{path}",
            data=body and json.dumps(body).encode(),
            headers={"Content-Type": "application/json", "Authorization": f"Bearer {token}"})
        try:
            with urllib.request.urlopen(request) as response:
                return response.status, json.load(response)
        except urllib.error.HTTPError as error:
            return error.code, json.load(error)

    def login(self, email, password=auth.PASSWORD):
        return self.call("/api/login", body={"email": email, "password": password})

    def test_role_comes_from_the_account(self):
        for email, home in (("manager", "/manager"), ("prakash", "/bdm"), ("oa0215", "/owner")):
            self.assertEqual(self.login(f"{email}@{auth.DOMAIN}")[1]["home"], home)
        self.assertEqual(self.login(f"manager@{auth.DOMAIN}", "nope")[0], 401)

    def test_each_role_sees_only_its_own_data(self):
        bdm = self.login(f"prakash@{auth.DOMAIN}")[1]["token"]
        owner = self.login(f"oa0215@{auth.DOMAIN}")[1]["token"]
        self.assertEqual(self.call("/api/manager")[0], 401)
        self.assertEqual(self.call("/api/manager", bdm)[0], 403)
        self.assertEqual(self.call("/api/today", owner)[0], 403)
        self.assertEqual(self.call("/api/outlet?code=OA0215", bdm)[0], 200)
        other = next(o["code"] for o in app.DATA["outlets"].values() if o["bdm"] != "BDM002")
        self.assertEqual(self.call(f"/api/outlet?code={other}", bdm)[0], 400)
        self.assertEqual(self.call("/api/owner", owner)[1]["code"], "OA0215")


if __name__ == "__main__":
    unittest.main()
