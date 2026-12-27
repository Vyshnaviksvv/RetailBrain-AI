"""Small deterministic question matcher. It is rule-based, not an LLM."""
import re
import pandas as pd

A, P, N = "ANSWERABLE", "PARTIALLY_ANSWERABLE", "NEEDS_EVIDENCE"
STORES = {"COLLEGE_SHOP": r"\bcollege\b", "RESIDENTIAL_SHOP": r"\b(residential|family)\b"}
WEEKS = {"Week 1": r"\b(week ?1|week one|first week)\b", "Week 2": r"\b(week ?2|week two|second week)\b"}
UNSUPPORTED = r"\b(why|cause[ds]?|because|profit|margin|cost|popular\w*|demand|predict\w*|forecast\w*|tomorrow|next week|stock\w*|customers?|today|yesterday|month|year|week ?[3-9])\b"


class Assistant:
    def __init__(self, base):
        self.weekly = pd.read_csv(base / "final" / "weekly_sales_summary.csv")
        self.days = pd.read_csv(base / "working" / "report_coverage_audit.csv")

    def row(self, store, week):
        w = self.weekly
        return w[(w.store_id == store) & (w.week == week)].iloc[0]

    def ask(self, question):
        """Return (classification, answer)."""
        q = question.lower().replace("'", "").replace("-", " ")
        stores = [s for s, p in STORES.items() if re.search(p, q)]
        weeks = [w for w, p in WEEKS.items() if re.search(p, q)]
        compare = re.search(r"\b(increase|decrease|compare|change|drop|fall|fell|grow|grew)\w*", q)
        if re.search(UNSUPPORTED, q):
            return N, "The records cannot establish this. Needed: stock, cost, promotion or future-period evidence."
        if len(stores) != 1:
            return N, "Please name one shop: College or Residential."
        store = stores[0]
        date = re.search(r"\b(\d{1,2}) ?dec(?:ember)?\b|\bdec(?:ember)? (\d{1,2})\b", q)
        if date:
            return self.day(store, f"2026-12-{int(date.group(1) or date.group(2)):02d}")
        if re.search(r"white bread|whole ?wheat|milk bread|discount|online|counter", q):
            return N, "This matcher does not break results down that way. See final/product_performance.csv."
        if compare:
            return self.compare(store)
        if len(weeks) != 1:
            return N, "Please say Week 1 (7-13 Dec) or Week 2 (14-20 Dec)."
        r = self.row(store, weeks[0])
        if re.search(r"\b(units?|loaves|loaf)\b", q):
            value = f"{r.units_sold} units"
        elif re.search(r"\b(transactions?|orders?)\b", q):
            value = f"{r.transaction_rows} transactions"
        elif re.search(r"\b(sales|sell|sold|revenue|takings)\b", q):
            value = f"₹{r.net_sales:,.0f}"
        else:
            return N, "Please ask for sales value, units or transactions."
        if r.total_type == "RECORDED_TOTAL":
            return A, f"{value} recorded."
        return P, (f"{value} known subtotal; incomplete ({r.missing_reports} missing report(s), "
                   f"{r.unresolved_rows} unresolved row(s)).")

    def compare(self, store):
        a, b = self.row(store, "Week 1"), self.row(store, "Week 2")
        diff = b.net_sales - a.net_sales
        text = f"Recorded net sales went from ₹{a.net_sales:,.0f} to ₹{b.net_sales:,.0f} ({diff / a.net_sales:+.1%})."
        if a.event_order_sales or b.event_order_sales:
            d2 = b.routine_net_sales - a.routine_net_sales
            text += (f" Excluding event orders: ₹{a.routine_net_sales:,.0f} to ₹{b.routine_net_sales:,.0f} "
                     f"({d2 / a.routine_net_sales:+.1%}).")
        complete = a.total_type == b.total_type == "RECORDED_TOTAL"
        return (A, text) if complete else (P, text + " At least one week is incomplete.")

    def day(self, store, date):
        d = self.days[(self.days.report_date == date) & (self.days.store_id == store)]
        if d.empty:
            return N, "That date is outside 7-20 December 2026."
        d = d.iloc[0]
        if d.day_state == "CONFIRMED_ZERO":
            return A, "Zero sales, confirmed by the manager."
        if d.day_state == "MISSING_UNKNOWN":
            return N, "Unknown: the report is missing and there are no rows. This is not zero."
        if d.day_state.startswith("CONFLICT"):
            return P, (f"₹{d.accepted_net_sales:,.0f} from {d.accepted_rows} rows, but the register says "
                       f"{d.report_status}. Ask the manager to resolve this.")
        return A, f"₹{d.accepted_net_sales:,.0f} recorded from {d.accepted_rows} rows."
