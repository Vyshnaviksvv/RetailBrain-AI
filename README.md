# RetailBrain AI (Quasar Level 0)

Checks a small retailer's sales records, explains every exclusion, and shows how far each total can be trusted. Rule-based; no AI model at this level.

> **All records are synthetic demonstration data.** They are not from a real shop or from AI Super 20.

## Headline result
The College Shop's recorded sales fell 43% from Week 1 to Week 2 (₹13,500 to ₹7,695). Excluding one event order, they moved from ₹7,600 to ₹7,695. Week 2 is an incomplete subtotal.

![Weekly sales](final/weekly_sales_comparison.png)

## Run it (validated on Windows with Python 3.13.13)
```bash
pip install -r requirements.txt
python scripts/run_all.py
```
Open `final/dashboard.html` afterwards.

## How it works
Raw files are checksum-verified, combined with line-level lineage, judged by rules R00-R15, matched to a 28 store-day report calendar, and summarised. A separate standard-library script recalculates the weekly figures.

## Folders
| Folder | Content |
|---|---|
| raw/ | Original files, unchanged |
| config/ | Business rules and raw checksums |
| retailbrain/ | Pipeline code and question matcher |
| working/ | Combined data, audit trail, versioned copies |
| final/ | Summaries, charts, dashboard, technical document, video script |
| evidence/ | Rules, findings, verification, tests, reproducibility |
| scripts/, tests/ | Run and check |
| docs/ | Data dictionary, completion matrix, changes, remaining work |

## What it cannot prove
That all sales were captured, why sales changed, product demand, stock, or profit.
