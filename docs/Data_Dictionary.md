# Dataset inventory and data dictionary

## Files
| File | Rows | Content |
|---|---|---|
| raw/week1_sales.csv | 70 | Original Week 1 transactions |
| raw/week2_sales.csv | 72 | Original Week 2 transactions |
| raw/daily_report_register.csv | 28 | Report arrival register |
| working/combined_unverified.csv | 142 | All rows plus lineage, before cleaning |
| working/preliminary_unverified_summary.csv | 4 | Totals before cleaning |
| working/row_level_audit.csv | 142 | Every row with its decision |
| working/verified_transactions.csv | 138 | Accepted rows ("verified" means passed the rules) |
| working/rejected_and_duplicate_audit.csv | 4 | Rejected, duplicate and unresolved rows |
| working/report_coverage_audit.csv | 28 | Expected store-days |
| final/weekly_sales_summary.csv | 4 | Weekly results |
| final/product_performance.csv | 12 | Week, shop and product |

## Source fields
| Field | Meaning |
|---|---|
| transaction_id | Event identifier |
| transaction_date | YYYY-MM-DD |
| store_id | Shop code |
| product | Product name |
| quantity | Loaves |
| unit_price | Rupees per loaf |
| discount_amount | Rupees off the row |
| sales_channel | Counter or Online |
| order_type | REGULAR or COLLEGE_EVENT |
| source_file (raw) | File name declared in the data; exported as declared_source_file |
| report_id, report_date, report_status, reported_sales_amount, notes | Register fields |

## Added fields
| Field | Meaning |
|---|---|
| raw_row_id | Position in the combined data |
| source_file, source_line | Actual file and line number |
| row_sha256 | Hash of the nine business fields |
| status, rule_id, reason | Decision and why |
| gross_amount, computable_amount | Before and after discount, where calculable |
| net_sales | Filled only for accepted rows |
| week | Week 1, Week 2 or OUT_OF_SCOPE |
| lookalike_group | Same details, different IDs (information only) |
| day_state | Coverage result for a store-day |
| total_type | RECORDED_TOTAL or KNOWN_SUBTOTAL_INCOMPLETE |
