"""Charts and a static HTML dashboard, built only from pipeline outputs."""
import html
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
FINAL = ROOT / "final"
w = pd.read_csv(FINAL / "weekly_sales_summary.csv")
p = pd.read_csv(FINAL / "product_performance.csv")
cov = pd.read_csv(ROOT / "working" / "report_coverage_audit.csv")
SHORT = {"COLLEGE_SHOP": "College", "RESIDENTIAL_SHOP": "Residential"}


def save(fig, name):
    fig.tight_layout()
    fig.savefig(FINAL / name, dpi=150, metadata={"Software": None})
    plt.close(fig)


fig, ax = plt.subplots(figsize=(9, 4.8))
for i, r in enumerate(w.itertuples()):
    hatch = "" if r.total_type == "RECORDED_TOTAL" else "//"
    ax.bar(i, r.routine_net_sales, color="#2f6690", hatch=hatch, edgecolor="white")
    ax.bar(i, r.event_order_sales, bottom=r.routine_net_sales, color="#e09f3e", hatch=hatch, edgecolor="white")
    ax.text(i, r.net_sales + 150, f"₹{r.net_sales:,.0f}", ha="center")
ax.set_xticks(range(len(w)), [f"{SHORT[r.store_id]}\n{r.week}" for r in w.itertuples()])
ax.set_title("Recorded net sales: blue = regular, orange = event order\nHatched = incomplete known subtotal")
ax.set_ylim(0, w.net_sales.max() * 1.12)
save(fig, "weekly_sales_comparison.png")

p["routine_units"] = p.units_sold - p.event_units
table = p.assign(col=p.store_id.map(SHORT) + " " + p.week).pivot(index="product", columns="col", values="routine_units")
ax = table.plot.bar(figsize=(9, 4.8), rot=0)
ax.set_title("Recorded units by product, event order excluded")
ax.set_xlabel("")
ax.set_ylabel("Units")
ax.legend(title="")
save(ax.figure, "product_units.png")


def table_html(df):
    return df.to_html(index=False, border=0, float_format=lambda v: f"{v:,.0f}")


LABEL = {"REPORTED": "Reported", "CONFIRMED_ZERO": "Confirmed zero", "MISSING_UNKNOWN": "Missing",
         "CONFLICT_MISSING_BUT_ROWS": "CONFLICT", "CONFLICT_ZERO_BUT_ROWS": "CONFLICT",
         "CONFLICT_RECEIVED_NO_ROWS": "CONFLICT"}
grid = "".join(
    f"<tr><td>{d}</td>" + "".join(
        f'<td class="{r.day_state.split("_")[0]}">{LABEL[r.day_state]} · ₹{r.accepted_net_sales:,.0f}</td>'
        for r in g.sort_values("store_id").itertuples()) + "</tr>"
    for d, g in cov.groupby("report_date"))
findings = pd.read_csv(ROOT / "evidence" / "Data_Issue_Findings_Register.csv", keep_default_na=False)
cols = ["week", "store_id", "transaction_rows", "units_sold", "discounts", "net_sales",
        "routine_net_sales", "total_type"]
(FINAL / "dashboard.html").write_text(f"""<!doctype html><html lang="en"><meta charset="utf-8">
<title>RetailBrain AI dashboard</title>
<style>body{{font-family:DejaVu Sans,Arial,sans-serif;margin:24px;max-width:1000px;color:#1d2630}}
table{{border-collapse:collapse;width:100%;font-size:13px}}td,th{{border:1px solid #ccd;padding:5px 8px;text-align:left}}
img{{max-width:100%}}.CONFLICT{{background:#f6b8b8}}.MISSING{{background:#f6d88a}}.CONFIRMED{{background:#c9e4f5}}
.note{{background:#fff4d6;padding:12px}}</style>
<h1>RetailBrain AI: what the records support</h1>
<p class="note">Synthetic demonstration data. Totals are recorded transactions, not proof of all sales.</p>
<h2>Weekly figures</h2>{table_html(w[cols])}<img src="weekly_sales_comparison.png" alt="Weekly sales">
<h2>Daily coverage</h2><table><tr><th>Date</th><th>College</th><th>Residential</th></tr>{grid}</table>
<h2>Products</h2><img src="product_units.png" alt="Product units">
<h2>Findings</h2>{findings[["finding_id","issue","evidence","decision_or_action","reason","classification"]].to_html(index=False,border=0)}
</html>""", encoding="utf-8", newline="\n")
print("Charts and dashboard written to final/")
