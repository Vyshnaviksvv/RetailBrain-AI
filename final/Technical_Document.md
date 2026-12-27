# RetailBrain AI: Level 0 Technical Document

## 1. Problem and value
A small retailer often has sales rows from several uploads and no easy way to know whether a total can be trusted. RetailBrain AI checks the records, explains every exclusion, and says what a total does and does not show. At L0 it is a rule-based investigation system. It contains no machine learning or language model.

**All data is synthetic demonstration data. It does not describe any real shop.**

## 2. Architecture
```
raw/*.csv + config/business_rules.json
   |  SHA-256 check against baseline
   v
ingest (lineage) -> rules R00-R15 -> coverage calendar -> summaries + money bridge
                        |                                   |
                    audit trail                     question matcher, charts

raw/*.csv -> independent_verification.py (standard library) -> compare with summaries
```
| Part | Role |
|---|---|
| retailbrain/core.py | Ingestion, rules, coverage, summaries |
| retailbrain/qa.py | Question matcher |
| retailbrain_pipeline.py | Entry point and logging |
| scripts/ | Verification, tests, reproducibility, visuals, run_all |

## 3. Results
| Week | Shop | Rows | Units | Discounts ₹ | Net ₹ | Status |
|---|---|---|---|---|---|---|
| 1 | College | 38 | 288 | 185 | 13,500 | Recorded total |
| 1 | Residential | 30 | 109 | 95 | 4,795 | Known subtotal: 1 report missing |
| 2 | College | 35 | 169 | 80 | 7,695 | Known subtotal: 1 unresolved row |
| 2 | Residential | 35 | 178 | 100 | 8,100 | Known subtotal: 1 unresolved row |

Dispositions of 142 rows: 137 VALID, 1 VALID_EVENT, 1 REJECTED, 2 UNRESOLVED, 1 DUPLICATE_UPLOAD.

## 4. Key findings
1. **The College Shop fall depends on one order.** Recorded sales fell from ₹13,500 to ₹7,695 (-43.0%). Without the ₹5,900 event order they moved from ₹7,600 to ₹7,695 (+1.25%). Week 2 is also a subtotal: accepting TXN_BAD_003 would add ₹80.
2. **The same applies to whole-wheat units at the College Shop:** 183 to 88 overall, but 63 to 88 without the event.
3. **11 December conflicts.** The register says the Residential report is MISSING, yet five rows worth ₹995 exist. They are counted as a known subtotal and the conflict stays open.
4. **Look-alikes are kept.** Five pairs share every detail except the ID.

These are descriptions of recorded rows. They do not establish demand, popularity or cause. The full register is evidence/Data_Issue_Findings_Register.csv.

## 5. Verification
- **Independent calculation:** a standard-library script reads only the raw files, restates the rules and matches rows, units, discounts and net sales for all four shop-weeks. The same project author and tooling wrote both, so it catches implementation errors, not a wrong rule.
- **Money bridge:** unverified total minus duplicates, rejected and unresolved amounts equals the accepted total. College Week 1: 13,680 − 260 − (−80) = 13,500. One unresolved row has no calculable amount.
- **Integrity checks:** tests/validation_results.csv.
- **Automated tests:** 10 unittest methods passed (10/10) on Windows with Python 3.13.13. Full workflow output is saved in tests/test_run_output.txt.
- **What is not verified:** the register has no amounts, so no total is reconciled against an outside source.

## 6. Questions and change testing
18 questions have hand-written expected classes (answerable, partially answerable, needs evidence). Five changes are applied to temporary copies: a quantity edit, a blank discount, a wrong price, a reused ID and a deleted register line. Each must produce the expected result, and restoring the input must restore identical output hashes. The questions were written alongside the matcher, so passing them does not measure how it handles new wording.

## 7. Reproducibility
Run `python scripts/run_all.py`. The check compares 12 CSV outputs from two clean folders with the project outputs by SHA-256. The complete workflow was also run successfully on Windows with Python 3.13.13. The reproducibility check reported 12/12 CSV outputs identical in this environment. This does not establish compatibility across all operating systems or Python versions. Chart images may differ between library versions and are not hashed.

## 8. Limitations
- Synthetic data, two weeks, two shops, three products.
- No stock, cost, profit, returns or promotion data.
- A rejected negative quantity may be a real return.
- Original per-shop upload files named in the data are not in the package.
- The matcher recognises a small fixed vocabulary.
- The checksum baseline detects accidental edits; anyone who can edit a raw file can also edit the baseline.

## 9. Future work
Collect daily totals recorded separately from the transaction rows; add a return transaction type; record stock-outs; let the owner close open findings with attached evidence; test the matcher with questions written by other people.
