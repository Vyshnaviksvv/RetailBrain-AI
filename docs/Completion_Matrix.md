# Task 1-7 completion matrix

Task wording follows the project brief. Compare it with the live Quasar page before submitting.

| Task | Requirement | Evidence | State |
|---|---|---|---|
| 1 | Business, products, prices, discounts, channels, weeks, policy | evidence/Business_Rules_and_Scope.md, config/business_rules.json | Done |
| 1 | Data dictionary | docs/Data_Dictionary.md | Done |
| 1 | Repeat purchases, duplicate, large order, zero day, missing report | raw/, findings F01-F03, F07, F08 | Done (the missing day has rows: conflict) |
| 2 | Preserved raw, combine, lineage | config/raw_checksums.sha256, working/combined_unverified.csv | Done |
| 2 | Preliminary summary with coverage | working/preliminary_unverified_summary.csv | Done |
| 3 | Anomalies by ID, impact, evidence needed | evidence/Detected_Anomalies.csv, Data_Issue_Findings_Register.csv | Done |
| 4 | Deterministic rules, audit, no imputation, versions | retailbrain/core.py, working/row_level_audit.csv, working/versions/ | Done |
| 5 | Independent weekly figures | evidence/Independent_Verification_All.csv, final/weekly_sales_summary.csv | Done |
| 5 | Reconciliation to source | evidence/Reconciliation_Bridge.csv | Done to source rows; no external amounts exist |
| 6 | Questions, wording, missing information | evidence/Shop_Owner_QA_and_Change_Tests.csv | Done (small vocabulary) |
| 6 | Change and restore | evidence/Change_Test_Results.csv | Done |
| 7 | Tests, reproducibility | tests/, evidence/Reproducibility_Check.txt, run_manifest.json | Passed on Windows, Python 3.13.13; 10/10 unit tests; 12/12 outputs identical |
| 7 | Visuals | final/*.png, evidence/screenshots/dashboard_render.png | Generated; personal screenshots of execution/dashboard still needed |
| 7 | Technical document, video script | final/Technical_Document.pdf, final/Video_Walkthrough_Script.md | Document and script prepared; video not recorded |

