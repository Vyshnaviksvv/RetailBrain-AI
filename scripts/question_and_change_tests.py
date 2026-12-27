"""Question tests (expected results written by hand) and input change tests on temporary copies."""
import csv, shutil, sys, tempfile
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from retailbrain.core import run, sha256
from retailbrain.qa import Assistant, A, P, N

# id, question, expected class, text the answer must contain
CASES = [
    ("Q1", "What were College Shop sales in Week 1?", A, "₹13,500"),
    ("Q2", "Show the College outlet revenue for the first week.", A, "₹13,500"),
    ("Q3", "How much did College Shop sell in Week 2?", P, "₹7,695"),
    ("Q4", "Did College Shop sales increase or decrease?", P, "₹7,600 to ₹7,695"),
    ("Q5", "Residential Shop sales in week one?", P, "₹4,795"),
    ("Q6", "Family shop revenue, second week?", P, "₹8,100"),
    ("Q7", "Was Residential Shop's 11 Dec sales zero?", P, "register says MISSING"),
    ("Q8", "Was Residential Shop's 10 December sales zero?", A, "Zero sales, confirmed"),
    ("Q9", "How many loaves did the college shop sell in week 1?", A, "288 units"),
    ("Q10", "Why did College Shop sales fall?", N, "cannot establish"),
    ("Q11", "Did whole-wheat bread definitely lose popularity at college?", N, "cannot establish"),
    ("Q12", "What profit did the College Shop make in Week 1?", N, "cannot establish"),
    ("Q13", "What were sales in Week 1?", N, "name one shop"),
    ("Q14", "What were College Shop sales?", N, "Week 1"),
    ("Q15", "College Shop sales in week 3?", N, "cannot establish"),
    ("Q16", "College Shop sales on 25 December?", N, "outside"),
    ("Q17", "College white bread sales in week 1?", N, "does not break"),
    ("Q18", "How did the hostel branch do initially?", N, "name one shop"),
]


def copy_project(tmp):
    for folder in ("raw", "config"):
        shutil.copytree(ROOT / folder, tmp / folder)


def edit_csv(path, change):
    with open(path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    rows = change(rows)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=rows[0].keys(), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def setv(tid, field, value):
    def change(rows):
        next(r for r in rows if r["transaction_id"] == tid)[field] = value
        return rows
    return change


def reuse_id(rows):
    return rows + [dict(next(r for r in rows if r["transaction_id"] == "TXN0001"), quantity="9")]


def drop_report(rows):
    return [r for r in rows if r["report_id"] != "RPT_2026-12-10_RESIDENTIAL_SHOP"]


def college_w1(result):
    weekly = result[2]
    return float(weekly[(weekly.week == "Week 1") & (weekly.store_id == "COLLEGE_SHOP")].net_sales.iloc[0])


def zero_day(result):
    cov = result[1]
    return cov[(cov.report_date == "2026-12-10") & (cov.store_id == "RESIDENTIAL_SHOP")].day_state.iloc[0]


# name, file, edit, observation, expected observation
CHANGES = [
    ("Quantity +1 on TXN0001", "week1_sales.csv", setv("TXN0001", "quantity", "4"), college_w1, 13545.0),
    ("Blank discount is set aside, not assumed zero", "week1_sales.csv", setv("TXN0001", "discount_amount", ""), college_w1, 13365.0),
    ("Wrong price is set aside", "week1_sales.csv", setv("TXN0001", "unit_price", "54"), college_w1, 13365.0),
    ("Reused ID with new content accepts neither", "week1_sales.csv", reuse_id, college_w1, 13365.0),
    ("Deleted register line becomes unknown, not zero", "daily_report_register.csv", drop_report, zero_day, "MISSING_UNKNOWN"),
]


def main():
    bot, rows, failed = Assistant(ROOT), [], 0
    for tid, question, expected, needle in CASES:
        cls, answer = bot.ask(question)
        ok = cls == expected and needle in answer
        failed += not ok
        rows.append([tid, question, expected, needle, cls, answer, "PASS" if ok else "FAIL"])
    write(ROOT / "evidence" / "Shop_Owner_QA_and_Change_Tests.csv",
          ["test_id", "question", "expected_class", "expected_text", "observed_class", "observed_answer", "result"], rows)

    changes = []
    outputs = ["working/row_level_audit.csv", "working/report_coverage_audit.csv", "final/weekly_sales_summary.csv"]
    for name, filename, edit, observe, expected in CHANGES:
        with tempfile.TemporaryDirectory() as folder:
            tmp = Path(folder)
            copy_project(tmp)
            run(tmp, check_raw=False)
            before = [sha256(tmp / o) for o in outputs]
            edit_csv(tmp / "raw" / filename, edit)
            observed = observe(run(tmp, check_raw=False))
            changed = before != [sha256(tmp / o) for o in outputs]
            shutil.copy(ROOT / "raw" / filename, tmp / "raw" / filename)
            run(tmp)
            restored = before == [sha256(tmp / o) for o in outputs]
        ok = observed == expected and changed and restored
        failed += not ok
        changes.append([name, expected, observed, changed, restored, "PASS" if ok else "FAIL"])
    write(ROOT / "evidence" / "Change_Test_Results.csv",
          ["change", "expected", "observed", "outputs_changed", "restored_identical", "result"], changes)
    print(f"{len(CASES)} question tests, {len(CHANGES)} change tests, {failed} failed")
    sys.exit(1 if failed else 0)


def write(path, header, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(header)
        w.writerows(rows)


if __name__ == "__main__":
    main()
