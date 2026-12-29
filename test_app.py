"""Run:  python -m unittest"""
import os
import tempfile
import unittest
from pathlib import Path

_tmp = tempfile.TemporaryDirectory()
os.environ["COUNTER_DB"] = str(Path(_tmp.name) / "test.db")

import app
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

    def test_needs_code_or_reason(self):
        with self.assertRaises(ValueError):
            app.save_visit(self.visit, self.conn)

    def test_wrong_then_right_code(self):
        code = app.issue_code(self.outlet["code"], self.conn)
        wrong = "0000" if code != "0000" else "1111"
        with self.assertRaises(ValueError):
            app.save_visit({**self.visit, "code": wrong}, self.conn)
        self.assertTrue(app.save_visit({**self.visit, "code": code}, self.conn)["confirmed"])

    def test_reason_saves_as_unconfirmed(self):
        result = app.save_visit({**self.visit, "noCodeReason": "Owner not available"}, self.conn)
        self.assertFalse(result["confirmed"])


if __name__ == "__main__":
    unittest.main()
