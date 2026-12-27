import csv, shutil, subprocess, sys, tempfile, unittest
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from retailbrain.core import clean, ingest, judge, load_config, run, verify_raw

CFG = load_config(ROOT)
GOOD = dict(transaction_id="T1", transaction_date="2026-12-07", store_id="COLLEGE_SHOP",
            product="Milk Bread", quantity="2", unit_price="45", discount_amount="0",
            sales_channel="Counter", order_type="REGULAR")


class Rules(unittest.TestCase):
    def test_each_rule(self):
        cases = [({}, "VALID"), ({"quantity": ""}, "UNRESOLVED"), ({"discount_amount": ""}, "UNRESOLVED"),
                 ({"quantity": "abc"}, "UNRESOLVED"), ({"transaction_date": "07/12/2026"}, "UNRESOLVED"),
                 ({"transaction_date": "2026-12-25"}, "REJECTED"), ({"quantity": "-1"}, "REJECTED"),
                 ({"quantity": "1.5"}, "REJECTED"), ({"unit_price": "0"}, "REJECTED"),
                 ({"discount_amount": "-5"}, "REJECTED"), ({"product": "X"}, "UNRESOLVED"),
                 ({"store_id": "X"}, "UNRESOLVED"), ({"sales_channel": "Phone"}, "UNRESOLVED"),
                 ({"order_type": "X"}, "UNRESOLVED"), ({"unit_price": "44"}, "UNRESOLVED"),
                 ({"discount_amount": "91"}, "UNRESOLVED"), ({"order_type": "COLLEGE_EVENT"}, "VALID_EVENT")]
        for change, expected in cases:
            with self.subTest(change=change):
                self.assertEqual(judge({**GOOD, **change}, CFG)[0], expected)

    def test_identical_copy_is_duplicate_but_conflict_accepts_neither(self):
        def statuses(second):
            rows = [dict(GOOD), {**GOOD, **second}]
            for i, r in enumerate(rows):
                r.update(raw_row_id=f"R{i}", row_sha256="|".join(r[k] for k in GOOD))
            return list(clean(pd.DataFrame(rows), CFG).status)
        self.assertEqual(statuses({}), ["VALID", "DUPLICATE_UPLOAD"])
        self.assertEqual(statuses({"quantity": "3"}), ["UNRESOLVED", "UNRESOLVED"])
        self.assertEqual(statuses({"transaction_id": "T2"}), ["VALID", "VALID"])


class Pipeline(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.base = Path(cls.tmp.name)
        for name in ("raw", "config"):
            shutil.copytree(ROOT / name, cls.base / name)
        cls.df, cls.cov, cls.weekly = run(cls.base)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_every_source_row_has_one_disposition_and_lineage(self):
        self.assertEqual(len(self.df), len(ingest(ROOT)))
        self.assertEqual(len(self.df), 142)
        self.assertTrue(self.df.raw_row_id.is_unique)
        for r in self.df.itertuples():
            with open(ROOT / "raw" / r.source_file, newline="") as f:
                self.assertTrue(list(csv.reader(f))[r.source_line - 1][0] == r.transaction_id)

    def test_genuine_identical_transactions_kept(self):
        pair = self.df[self.df.transaction_id.isin(["TXN_IDENTICAL_A", "TXN_IDENTICAL_B"])]
        self.assertEqual(list(pair.status), ["VALID", "VALID"])

    def test_zero_missing_and_conflict_are_distinct(self):
        res = self.cov[self.cov.store_id == "RESIDENTIAL_SHOP"].set_index("report_date").day_state
        self.assertEqual(res["2026-12-10"], "CONFIRMED_ZERO")
        self.assertEqual(res["2026-12-11"], "CONFLICT_MISSING_BUT_ROWS")

    def test_weekly_figures(self):
        got = {(r.week, r.store_id): (r.net_sales, r.total_type) for r in self.weekly.itertuples()}
        sub = "KNOWN_SUBTOTAL_INCOMPLETE"
        self.assertEqual(got, {("Week 1", "COLLEGE_SHOP"): (13500, "RECORDED_TOTAL"),
                               ("Week 1", "RESIDENTIAL_SHOP"): (4795, sub),
                               ("Week 2", "COLLEGE_SHOP"): (7695, sub),
                               ("Week 2", "RESIDENTIAL_SHOP"): (8100, sub)})

    def test_changed_raw_file_is_refused(self):
        with tempfile.TemporaryDirectory() as folder:
            tmp = Path(folder)
            for name in ("raw", "config"):
                shutil.copytree(ROOT / name, tmp / name)
            with open(tmp / "raw" / "week1_sales.csv", "a") as f:
                f.write("\n")
            with self.assertRaises(ValueError):
                verify_raw(tmp)

    def test_findings_register_covers_every_exception(self):
        text = (ROOT / "evidence" / "Data_Issue_Findings_Register.csv").read_text(encoding="utf-8")
        for r in self.df[self.df.status != "VALID"].itertuples():
            self.assertIn(r.transaction_id, text)


class Scripts(unittest.TestCase):
    def test_independent_verification(self):
        self.assertEqual(subprocess.run([sys.executable, str(ROOT / "scripts" / "independent_verification.py")],
                                        capture_output=True).returncode, 0)

    def test_questions_and_changes(self):
        self.assertEqual(subprocess.run([sys.executable, str(ROOT / "scripts" / "question_and_change_tests.py")],
                                        capture_output=True).returncode, 0)


if __name__ == "__main__":
    unittest.main()
