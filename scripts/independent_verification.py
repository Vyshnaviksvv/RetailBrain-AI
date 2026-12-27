"""Recompute weekly figures from raw CSVs with the standard library only.

Shares no code and no config with the pipeline; the rules are restated here on purpose.
"""
import csv, sys
from decimal import Decimal, InvalidOperation
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PRICE = {"White Bread": 40, "Whole-wheat Bread": 50, "Milk Bread": 45}
STORES = ("COLLEGE_SHOP", "RESIDENTIAL_SHOP")
FIELDS = ("transaction_id", "transaction_date", "store_id", "product", "quantity",
          "unit_price", "discount_amount", "sales_channel", "order_type")


def acceptable(r):
    try:
        q, p, d = Decimal(r["quantity"]), Decimal(r["unit_price"]), Decimal(r["discount_amount"])
    except InvalidOperation:
        return False
    return (all(r[f].strip() for f in FIELDS) and "2026-12-07" <= r["transaction_date"] <= "2026-12-20"
            and q > 0 and q == int(q) and p == PRICE.get(r["product"]) and 0 <= d <= q * p
            and r["store_id"] in STORES and r["sales_channel"] in ("Counter", "Online")
            and r["order_type"] in ("REGULAR", "COLLEGE_EVENT"))


def main():
    rows = []
    for path in sorted((ROOT / "raw").glob("week*_sales.csv")):
        with open(path, newline="", encoding="utf-8") as f:
            rows += list(csv.DictReader(f))
    versions = {}
    for r in rows:
        versions.setdefault(r["transaction_id"], set()).add(tuple(r[f] for f in FIELDS))
    seen, totals = set(), {}
    for r in rows:
        tid = r["transaction_id"]
        if tid in seen or len(versions[tid]) > 1 or not acceptable(r):
            continue
        seen.add(tid)
        key = ("Week 1" if r["transaction_date"] <= "2026-12-13" else "Week 2", r["store_id"])
        t = totals.setdefault(key, [0, 0, Decimal(0), Decimal(0)])
        t[0] += 1
        t[1] += int(Decimal(r["quantity"]))
        t[2] += Decimal(r["discount_amount"])
        t[3] += Decimal(r["quantity"]) * Decimal(r["unit_price"]) - Decimal(r["discount_amount"])

    with open(ROOT / "final" / "weekly_sales_summary.csv", newline="", encoding="utf-8") as f:
        pipeline = {(r["week"], r["store_id"]): r for r in csv.DictReader(f)}
    out, failures = [], 0
    for key in sorted(set(totals) | set(pipeline)):
        n, units, disc, net = totals.get(key, [0, 0, Decimal(0), Decimal(0)])
        p = pipeline[key]
        match = (n == int(p["transaction_rows"]) and units == int(p["units_sold"])
                 and disc == Decimal(p["discounts"]) and net == Decimal(p["net_sales"]))
        failures += not match
        out.append([*key, n, units, disc, net, p["net_sales"], "MATCH" if match else "MISMATCH"])
    header = ["week", "store_id", "transactions", "units", "discounts", "independent_net_sales",
              "pipeline_net_sales", "result"]
    for name, data in [("Independent_Verification_All.csv", out),
                       ("Independent_Verification_College_Shop.csv", [r for r in out if r[1] == "COLLEGE_SHOP"])]:
        with open(ROOT / "evidence" / name, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f, lineterminator="\n")
            w.writerow(header)
            w.writerows(data)
    for r in out:
        print(*r, sep=" | ")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
