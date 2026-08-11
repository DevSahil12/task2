# Audit Note — Task 2: Pre-Project Data Profiling & Audit
_Dataset: `customer_orders_raw.csv` — 8,240 rows_

## Summary
Profiling surfaced **17 distinct data-quality issues**: **5 HIGH**, **7 MEDIUM**, **5 LOW** severity. HIGH-severity issues break correctness guarantees (non-unique primary key, exact duplicate rows, impossible domain values) and must be resolved before any downstream analysis. MEDIUM issues will distort aggregates/groupings if ignored (partial missingness, fragmented categories). LOW issues are noted but unlikely to change conclusions.

## Severity rubric used
- **HIGH** — breaks correctness/uniqueness (duplicate primary key, exact duplicate rows, values outside a valid domain range) OR >25% missing on a column central to analysis.
- **MEDIUM** — 10-25% missing, moderate outlier rate (1-5%), or categorical labels that fragment groupings (e.g. city names).
- **LOW** — <10% missing, small outlier tails (<1%), minor formatting quirks.

## Issue-by-issue reasoning (see data_quality_issues.csv for the full table)

### DQ-001 · Missingness · `customer_rating` — HIGH
30.02% of values are missing (2474 rows).

**Proposed fix:** Expected — ratings only exist for delivered orders. Treat as structurally missing (MNAR); do not impute, exclude from rating averages using a denominator of delivered orders only.

### DQ-009 · Duplicates · `order_id` — HIGH
Primary key 'order_id' is NOT unique: 238 key values repeat across 478 rows, with conflicting data (e.g. different total_amount) — the key cannot be trusted for joins.

**Proposed fix:** Investigate root cause with the source team (likely upstream re-processing bug). Until fixed, re-key on (order_id, order_date) or add a surrogate row_id before any join/merge, and reconcile conflicting rows by keeping the latest by order_date.

### DQ-008 · Duplicates · `(all columns)` — HIGH
121 fully duplicated rows found (likely double-submitted forms / retried requests).

**Proposed fix:** Drop with df.drop_duplicates(keep='first') after confirming with the source system that these are true resubmissions and not two legitimately identical orders.

### DQ-014 · Invalid Value (domain rule) · `customer_age` — HIGH
customer_age ranges from -5.0 to 999.0, outside a plausible human age range (13-100) — indicates manual-entry or unit errors.

**Proposed fix:** Enforce a domain constraint (13 <= age <= 100) at ingestion; route violating rows to a review queue rather than silently clipping, since clipping would hide the upstream bug.

### DQ-015 · Invalid Value (domain rule) · `quantity` — HIGH
quantity has a minimum of -1.0, but quantity cannot be negative for a standard order line.

**Proposed fix:** Negative quantity almost always encodes a return/refund. Split into a proper `order_type` (SALE/RETURN) column instead of overloading `quantity`'s sign.

### DQ-002 · Missingness · `discount_pct` — MEDIUM
18.05% of values are missing (1487 rows).

**Proposed fix:** Missing = no promo code applied. Impute as 0 rather than dropping rows, and add an `had_promo_code` flag before imputing.

### DQ-003 · Missingness · `customer_age` — MEDIUM
15.85% of values are missing (1306 rows).

**Proposed fix:** Impute with median age per (city, product_category) segment rather than global median, and add an `age_imputed` flag so downstream models can discount imputed rows.

### DQ-010 · Duplicates · `customer_name + email` — MEDIUM
1199 rows share the same (name, email) pair under case/whitespace differences — possible duplicate customer records, not just duplicate orders.

**Proposed fix:** Normalize name/email (trim, lowercase) before any customer-level aggregation (e.g. lifetime value, repeat-purchase rate) to avoid splitting one customer into two.

### DQ-013 · Outliers / Distribution · `total_amount` — MEDIUM
282 values (3.42%) fall outside the IQR fence [-2132.31, 6099.36]; skew=26.673.

**Proposed fix:** Recompute total_amount from unit_price * quantity * (1-discount) and flag rows where the stored value disagrees by >1% — indicates a stale or manually overridden total rather than a true outlier to delete.

### DQ-011 · Outliers / Distribution · `unit_price` — MEDIUM
216 values (2.62%) fall outside the IQR fence [-345.69, 1859.28]; skew=19.785.

**Proposed fix:** Cap or flag prices above a business-defined ceiling (e.g. > 3x category median); investigate as likely decimal/currency entry errors rather than genuine premium products before deleting.

### DQ-016 · Categorical Consistency · `city` — MEDIUM
13 groups of labels in 'city' likely represent the same real-world value but are spelled/cased differently (e.g. ['Ahmedabad', 'Amdavad', 'ahmedabad']).

**Proposed fix:** Build a canonical lookup/mapping table for 'city' (e.g. Bangalore/Banglore/BLR -> 'Bengaluru') and apply it at ingestion, not at analysis time, so every downstream query benefits.

### DQ-017 · Categorical Consistency · `payment_method` — MEDIUM
9 groups of labels in 'payment_method' likely represent the same real-world value but are spelled/cased differently (e.g. ['Credit Card', 'Debit Card', 'credit card', 'debit card']).

**Proposed fix:** Build a canonical lookup/mapping table for 'payment_method' (e.g. Bangalore/Banglore/BLR -> 'Bengaluru') and apply it at ingestion, not at analysis time, so every downstream query benefits.

### DQ-004 · Missingness · `email` — LOW
8.91% of values are missing (734 rows).

**Proposed fix:** Guest-checkout orders lack email. Keep rows for order-level analysis; exclude from any customer-contact / email-campaign extracts, and flag with `contactable = False`.

### DQ-005 · Missingness · `delivery_status` — LOW
5.05% of values are missing (416 rows).

**Proposed fix:** Likely a sync-lag from the courier API. Backfill from courier API where possible; otherwise label as 'Unknown' rather than silently dropping.

### DQ-006 · Missingness · `product_category` — LOW
1.99% of values are missing (164 rows).

**Proposed fix:** Small legacy gap. Backfill from `product_name` using a lookup table; drop remaining unresolved rows only from category-level aggregates.

### DQ-012 · Outliers / Distribution · `customer_age` — LOW
26 values (0.37%) fall outside the IQR fence [-7.0, 89.0]; skew=21.848.

**Proposed fix:** Set a valid domain range (e.g. 13-100); route rows outside it to a review queue and treat as missing rather than deleting the whole order.

### DQ-007 · Missingness · `quantity` — LOW
0.13% of values are missing (11 rows).

**Proposed fix:** Quantify whether missing is random (MCAR) or systematic; if <5% and MCAR, impute or drop rows for that analysis; otherwise investigate the upstream source before deciding.

## Answers to the study-guide's brainstorming questions
**Which quality issues would silently break a later forecast or dashboard?**  The non-unique `order_id` primary key is the most dangerous: any join or groupby on `order_id` will silently double-count or overwrite rows without throwing an error. Inconsistent city labels (`Bangalore`/`Banglore`/`BLR`) would silently fragment a 'revenue by city' dashboard into many small slices instead of one accurate one — no error, just a quietly wrong chart.

**If a column is 40% null, is it salvageable?**  It depends on *why* it's null. `customer_rating` here is ~30% null but that's expected (only delivered orders get rated) — it's salvageable as long as the denominator for any rate/average is restricted to delivered orders, not all orders. A column that's 40% null for no discernible reason (MCAR with no explanation) is much riskier to impute and should be flagged for the source team rather than silently filled.

**What does 'clean enough' mean for this project's decisions?**  Clean enough here means: the primary key is trustworthy for joins, category labels are canonicalised before any group-by, and every numeric column used in a forecast has its outliers explicitly reviewed (capped/flagged/corrected) rather than left to silently skew a mean. It does **not** mean zero missing values — some missingness (like `customer_rating`) is structural, not a defect.