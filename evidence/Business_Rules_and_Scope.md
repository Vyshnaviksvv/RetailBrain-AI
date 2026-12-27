# Business scope, schema and reporting policy

## Business (fictional)
Nisha's Bread & Bakery, two shops: `COLLEGE_SHOP` (college community) and `RESIDENTIAL_SHOP` (nearby families).

| Product | Unit price (₹) |
|---|---|
| White Bread | 40 |
| Whole-wheat Bread | 50 |
| Milk Bread | 45 |

The price list was written down from the synthetic records; it is not an external price source.

- Channels: Counter, Online. Order types: REGULAR, COLLEGE_EVENT.
- Discount: a rupee amount per transaction row, from 0 up to the gross amount.
- Weeks: Week 1 is 7-13 December 2026; Week 2 is 14-20 December 2026.
- One daily report is expected per shop per day: 14 per shop, 28 in total.
- Net sales = quantity × unit price − discount.

## Schema
`sales (one row per transaction ID)` links to the product list by `product` and to `daily report` by (`store_id`, date).

## Row rules (first failing rule wins)
| Rule | Condition | Status |
|---|---|---|
| R01 | A required field is blank | UNRESOLVED |
| R02 | Number or date unreadable | UNRESOLVED |
| R03 | Date outside 7-20 Dec | REJECTED |
| R04 | Quantity not a positive whole number | REJECTED |
| R05 | Price not positive | REJECTED |
| R06 | Negative discount | REJECTED |
| R07-R10 | Unknown product, shop, channel or order type | UNRESOLVED |
| R11 | Price differs from price list | UNRESOLVED |
| R12 | Discount exceeds gross amount | UNRESOLVED |
| R13 | Same ID, identical content | later copy DUPLICATE_UPLOAD |
| R14 | Same ID, different content | every copy UNRESOLVED |
| R15 | Passing college event order | VALID_EVENT |
| R00 | All checks pass | VALID |

Accepted = VALID + VALID_EVENT. Look-alike rows with different IDs are flagged and kept.

## Report policy
- `RECEIVED`: a report arrived. It does not prove every sale was captured.
- `CONFIRMED_ZERO`: the manager confirmed no sales.
- `MISSING`, or no register line at all: unknown, never zero.
- A register status that disagrees with the rows is a CONFLICT and is not resolved automatically.
- `RECORDED_TOTAL`: all seven days reported or confirmed zero, no conflict, no unresolved row. It is still a recorded total, not a proven one.
- `KNOWN_SUBTOTAL_INCOMPLETE`: anything else.
- Rejected rows do not make a week incomplete, but stay listed as open queries (see F04).

## Provenance
All records are synthetic, invented for this demonstration. None come from a real shop or from AI Super 20. Deliberately planted cases: the `TXN_*` IDs, the repeated `TXN0005` row, and the 10 and 11 December register entries for the Residential Shop. Files in `raw/` are never edited; their SHA-256 values are in `config/raw_checksums.sha256`.
