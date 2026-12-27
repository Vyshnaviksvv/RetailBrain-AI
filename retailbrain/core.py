"""Ingestion, validation rules, lineage, coverage and summaries."""
import hashlib, json, logging
from pathlib import Path
import pandas as pd

log = logging.getLogger("retailbrain")
ACCEPTED = ["VALID", "VALID_EVENT"]
BUSINESS = ["transaction_id", "transaction_date", "store_id", "product", "quantity",
            "unit_price", "discount_amount", "sales_channel", "order_type"]
NUMERIC = ["quantity", "unit_price", "discount_amount"]


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write_csv(df, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False, lineterminator="\n")


def load_config(base):
    return json.loads((base / "config" / "business_rules.json").read_text(encoding="utf-8"))


def verify_raw(base):
    """Stop if any original raw file differs from its recorded SHA-256."""
    for line in (base / "config" / "raw_checksums.sha256").read_text().splitlines():
        expected, name = line.split()
        if sha256(base / "raw" / name) != expected:
            raise ValueError(f"Raw file changed since baseline: {name}")


def ingest(base):
    """Combine weekly files as text (nothing is coerced) and attach lineage."""
    frames = []
    files = sorted((base / "raw").glob("week*_sales.csv"))
    if not files:
        raise FileNotFoundError("No raw/week*_sales.csv files found")
    for path in files:
        df = pd.read_csv(path, dtype=str, keep_default_na=False)
        missing = set(BUSINESS + ["source_file"]) - set(df.columns)
        if missing:
            raise ValueError(f"{path.name}: missing columns {sorted(missing)}")
        df = df.rename(columns={"source_file": "declared_source_file"})
        df["source_file"] = path.name
        df["source_line"] = range(2, len(df) + 2)
        frames.append(df)
        log.info("Loaded %s rows from %s", len(df), path.name)
    raw = pd.concat(frames, ignore_index=True)
    raw.insert(0, "raw_row_id", [f"RAW{i:05d}" for i in range(1, len(raw) + 1)])
    raw["row_sha256"] = [hashlib.sha256("|".join(r).encode()).hexdigest()
                         for r in raw[BUSINESS].itertuples(index=False)]
    return raw


def week_of(date_text, cfg):
    for name, (start, end) in cfg["weeks"].items():
        if start <= date_text <= end:
            return name
    return "OUT_OF_SCOPE"


def judge(row, cfg):
    """Return (status, rule_id, reason) for one row. First failing rule wins."""
    empty = [c for c in BUSINESS if not str(row[c]).strip()]
    if empty:
        return "UNRESOLVED", "R01", "Missing " + ", ".join(empty) + "; not imputed"
    try:
        qty, price, disc = (float(row[c]) for c in NUMERIC)
        date_ok = pd.Timestamp(row["transaction_date"]).strftime("%Y-%m-%d") == row["transaction_date"]
    except ValueError:
        return "UNRESOLVED", "R02", "Number or date cannot be read"
    if not date_ok:
        return "UNRESOLVED", "R02", "Date is not in YYYY-MM-DD form"
    if week_of(row["transaction_date"], cfg) == "OUT_OF_SCOPE":
        return "REJECTED", "R03", "Date is outside the reporting window"
    if not (qty > 0 and qty.is_integer()):
        return "REJECTED", "R04", "Quantity must be a positive whole number"
    if not price > 0:
        return "REJECTED", "R05", "Unit price must be positive"
    if not disc >= 0:
        return "REJECTED", "R06", "Discount cannot be negative"
    if row["product"] not in cfg["products"]:
        return "UNRESOLVED", "R07", "Product is not in the product list"
    if row["store_id"] not in cfg["stores"]:
        return "UNRESOLVED", "R08", "Unknown store ID"
    if row["sales_channel"] not in cfg["sales_channels"]:
        return "UNRESOLVED", "R09", "Unknown sales channel"
    if row["order_type"] not in cfg["order_types"]:
        return "UNRESOLVED", "R10", "Unknown order type"
    if price != cfg["products"][row["product"]]:
        return "UNRESOLVED", "R11", "Unit price differs from the price list"
    if disc > qty * price:
        return "UNRESOLVED", "R12", "Discount is larger than the gross amount"
    if row["order_type"] == "COLLEGE_EVENT":
        return "VALID_EVENT", "R15", "Genuine bulk event order; also reported separately"
    return "VALID", "R00", "All checks passed"


def clean(raw, cfg):
    df = raw.copy()
    verdicts = [judge(row, cfg) for row in df.to_dict("records")]
    df["status"], df["rule_id"], df["reason"] = zip(*verdicts)
    # Same transaction ID: identical content is a re-upload, different content is a conflict.
    for tid, group in df[df["transaction_id"] != ""].groupby("transaction_id", sort=False):
        if len(group) == 1:
            continue
        if group["row_sha256"].nunique() == 1:
            later = group.index[1:]
            df.loc[later, ["status", "rule_id"]] = ["DUPLICATE_UPLOAD", "R13"]
            df.loc[later, "reason"] = f"Identical copy of {group.iloc[0]['raw_row_id']} ({tid})"
        else:
            df.loc[group.index, ["status", "rule_id"]] = ["UNRESOLVED", "R14"]
            df.loc[group.index, "reason"] = f"{tid} reused with different content; none accepted"
    for c in NUMERIC:
        df[c] = pd.to_numeric(df[c], errors="coerce")
    df["gross_amount"] = df["quantity"] * df["unit_price"]
    df["computable_amount"] = df["gross_amount"] - df["discount_amount"]
    df["net_sales"] = df["computable_amount"].where(df["status"].isin(ACCEPTED))
    df["week"] = [week_of(d, cfg) for d in df["transaction_date"]]
    # Look-alikes are flagged for transparency only; they never change the status.
    keys = [c for c in BUSINESS if c != "transaction_id"]
    ok = df[df["status"].isin(ACCEPTED)]
    df["lookalike_group"] = ""
    number = 0
    for _, group in ok.groupby(keys, sort=False):
        if len(group) > 1:
            number += 1
            df.loc[group.index, "lookalike_group"] = f"LA{number:02d}"
    return df


def coverage(base, df, cfg):
    """One row per expected store-day, built from the calendar, not from the register."""
    reg = pd.read_csv(base / "raw" / "daily_report_register.csv", dtype=str, keep_default_na=False)
    if reg.duplicated(["report_date", "store_id"]).any():
        raise ValueError("Report register has two entries for one store-day")
    lookup = {(r.report_date, r.store_id): r for r in reg.itertuples()}
    rows = []
    for week, (start, end) in cfg["weeks"].items():
        for day in pd.date_range(start, end).strftime("%Y-%m-%d"):
            for store in cfg["stores"]:
                entry = lookup.get((day, store))
                status = entry.report_status if entry else "MISSING"
                if status not in ("RECEIVED", "MISSING", "CONFIRMED_ZERO"):
                    raise ValueError(f"Unknown report status {status!r}")
                here = df[(df.transaction_date == day) & (df.store_id == store)]
                acc = here[here.status.isin(ACCEPTED)]
                if status == "CONFIRMED_ZERO":
                    state = "CONFLICT_ZERO_BUT_ROWS" if len(here) else "CONFIRMED_ZERO"
                elif status == "MISSING":
                    state = "CONFLICT_MISSING_BUT_ROWS" if len(here) else "MISSING_UNKNOWN"
                else:
                    state = "REPORTED" if len(here) else "CONFLICT_RECEIVED_NO_ROWS"
                rows.append(dict(week=week, report_date=day, store_id=store, report_status=status,
                                 in_register=bool(entry), source_rows=len(here),
                                 accepted_rows=len(acc), accepted_net_sales=acc.net_sales.sum(),
                                 day_state=state,
                                 notes=entry.notes if entry else "No register entry"))
    return pd.DataFrame(rows)


def weekly_summary(df, cov, cfg):
    rows = []
    for week in cfg["weeks"]:
        for store in cfg["stores"]:
            all_rows = df[(df.week == week) & (df.store_id == store)]
            acc = all_rows[all_rows.status.isin(ACCEPTED)]
            days = cov[(cov.week == week) & (cov.store_id == store)]
            unresolved = int((all_rows.status == "UNRESOLVED").sum())
            missing = int((days.report_status == "MISSING").sum())
            conflicts = int(days.day_state.str.startswith("CONFLICT").sum())
            event = acc.loc[acc.order_type == "COLLEGE_EVENT", "net_sales"].sum()
            complete = not (unresolved or missing or conflicts)
            rows.append(dict(
                week=week, store_id=store, transaction_rows=len(acc), units_sold=int(acc.quantity.sum()),
                gross_sales=acc.gross_amount.sum(), discounts=acc.discount_amount.sum(),
                net_sales=acc.net_sales.sum(), event_order_sales=event,
                routine_net_sales=acc.net_sales.sum() - event,
                expected_reports=len(days), reports_received=int((days.report_status == "RECEIVED").sum()),
                missing_reports=missing,
                confirmed_zero_reports=int((days.report_status == "CONFIRMED_ZERO").sum()),
                unresolved_rows=unresolved,
                rejected_rows=int((all_rows.status == "REJECTED").sum()),
                total_type="RECORDED_TOTAL" if complete else "KNOWN_SUBTOTAL_INCOMPLETE"))
    return pd.DataFrame(rows)


def bridge(df, cfg):
    """Explain every rupee between the unverified total and the accepted total."""
    rows = []
    for week in cfg["weeks"]:
        for store in cfg["stores"]:
            g = df[(df.week == week) & (df.store_id == store)]
            part = lambda s: g.loc[g.status == s, "computable_amount"].sum()
            row = dict(week=week, store_id=store, unverified_total=g.computable_amount.sum(),
                       less_duplicates=part("DUPLICATE_UPLOAD"), less_rejected=part("REJECTED"),
                       less_unresolved_computable=part("UNRESOLVED"), accepted_total=g.net_sales.sum(),
                       unresolved_rows_without_amount=int(
                           ((g.status == "UNRESOLVED") & g.computable_amount.isna()).sum()))
            row["balances"] = abs(row["unverified_total"] - row["less_duplicates"] - row["less_rejected"]
                                  - row["less_unresolved_computable"] - row["accepted_total"]) < 0.005
            rows.append(row)
    return pd.DataFrame(rows)


def run(base, check_raw=True):
    base = Path(base)
    if check_raw:
        verify_raw(base)
    cfg = load_config(base)
    work, final, evidence = base / "working", base / "final", base / "evidence"
    raw = ingest(base)
    write_csv(raw, work / "combined_unverified.csv")
    df = clean(raw, cfg)
    cov = coverage(base, df, cfg)
    weekly = weekly_summary(df, cov, cfg)

    prelim = df.groupby(["week", "store_id"], as_index=False).agg(
        preliminary_transaction_rows=("raw_row_id", "count"),
        preliminary_sales_unverified=("computable_amount", "sum"),
        rows_without_amount=("computable_amount", lambda s: int(s.isna().sum())))
    counts = cov.assign(received=cov.report_status == "RECEIVED", missing=cov.report_status == "MISSING",
                        zero=cov.report_status == "CONFIRMED_ZERO").groupby(
        ["week", "store_id"], as_index=False).agg(
        expected_reports=("report_date", "count"), reports_received=("received", "sum"),
        missing_reports=("missing", "sum"), confirmed_zero_reports=("zero", "sum"))
    prelim = prelim.merge(counts, on=["week", "store_id"], how="outer")
    prelim["summary_status"] = "UNVERIFIED: before row-level cleaning"
    write_csv(prelim, work / "preliminary_unverified_summary.csv")

    accepted = df[df.status.isin(ACCEPTED)]
    write_csv(df, work / "row_level_audit.csv")
    write_csv(df[~df.status.isin(ACCEPTED)], work / "rejected_and_duplicate_audit.csv")
    write_csv(accepted, work / "verified_transactions.csv")
    write_csv(cov, work / "report_coverage_audit.csv")
    write_csv(weekly, final / "weekly_sales_summary.csv")
    write_csv(accepted.groupby(["week", "store_id", "product"], as_index=False).agg(
        units_sold=("quantity", "sum"), net_sales=("net_sales", "sum"),
        event_units=("quantity", lambda s: s[accepted.loc[s.index, "order_type"] == "COLLEGE_EVENT"].sum())),
        final / "product_performance.csv")
    write_csv(df.groupby("status").size().rename("row_count").reset_index(), final / "data_quality_summary.csv")
    money = bridge(df, cfg)
    write_csv(money, evidence / "Reconciliation_Bridge.csv")

    anomalies = [dict(record_id=r.transaction_id, raw_row_id=r.raw_row_id, type=r.status, rule_id=r.rule_id,
                      detail=r.reason) for r in df[df.status != "VALID"].itertuples()]
    anomalies += [dict(record_id=r.transaction_id, raw_row_id=r.raw_row_id, type="LOOKALIKE_KEPT",
                       rule_id="INFO", detail=r.lookalike_group) for r in df[df.lookalike_group != ""].itertuples()]
    anomalies += [dict(record_id=f"RPT_{r.report_date}_{r.store_id}", raw_row_id="", type=r.day_state,
                       rule_id="COVERAGE", detail=f"{r.source_rows} source rows")
                  for r in cov[cov.day_state != "REPORTED"].itertuples()]
    write_csv(pd.DataFrame(anomalies), evidence / "Detected_Anomalies.csv")

    canon = accepted.transaction_id
    checks = [
        ("Every source row has one disposition", int(df.status.notna().sum()), len(raw)),
        ("Raw row IDs are unique", df.raw_row_id.nunique(), len(raw)),
        ("Duplicate IDs among accepted rows", int(canon.duplicated().sum()), 0),
        ("Accepted rows with non-positive quantity", int((accepted.quantity <= 0).sum()), 0),
        ("Accepted rows without net amount", int(accepted.net_sales.isna().sum()), 0),
        ("Store-days in coverage table", len(cov), 28),
        ("Money bridge rows that do not balance", int((~money.balances).sum()), 0),
        ("Weekly total equals accepted rows", float(weekly.net_sales.sum()), float(accepted.net_sales.sum())),
    ]
    result = pd.DataFrame(checks, columns=["test", "observed", "expected"])
    result["passed"] = result.observed == result.expected
    write_csv(result, base / "tests" / "validation_results.csv")
    if check_raw and not result.passed.all():
        raise AssertionError("Integrity check failed; see tests/validation_results.csv")
    log.info("Accepted %s of %s rows", len(accepted), len(raw))
    return df, cov, weekly
