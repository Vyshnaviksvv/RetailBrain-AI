# Changes compared with the original ZIP

The three files in `raw/` are byte-identical to the originals.

## Errors and weaknesses fixed
| Original | Now |
|---|---|
| 11 Dec described as missing although 5 rows exist | Flagged as a conflict (F08) |
| College -43% reported without noting the event order | Both views shown |
| Reproducibility check edited a file the pipeline never read | Edits pipeline inputs in temporary copies |
| Blank discount passed validation and silently dropped out of totals (none in current data) | UNRESOLVED |
| Out-of-window dates would be accepted | REJECTED |
| Same ID with different content treated as a duplicate | Conflict; none accepted |
| Expected reports counted from the register itself | Counted from the calendar |
| Question answers had no expected results to compare | Expected and observed, PASS/FAIL |
| Test logs contained tracebacks from an unrelated tool | Removed and replaced by real run output |
| Verification covered the College Shop only | All four shop-weeks |

## Status changes
TXN_BAD_002 and TXN_BAD_003 moved from REJECTED to UNRESOLVED. Accepted rows (138) and all weekly net totals are unchanged.

## Added
retailbrain/ package, config/, logging, lineage, money bridge, anomaly list, run manifest, dashboard, data dictionary, completion matrix, findings F09-F12.

## Rewritten
Pipeline, three scripts, tests, README, business rules, technical document (Markdown and PDF), video script, submission checklist. Test count went from 4 to 10.
