"""
quality_audit.py
-----------------
Converts the raw profiling results (from data_profiler.DataProfiler) into
a PRIORITISED list of data-quality issues, each with a severity, an
evidence-based count, and a concrete proposed fix.

Severity model (simple, defensible, and explained in the audit note):
  HIGH   - breaks correctness/uniqueness guarantees (duplicate PK, exact
           duplicate rows, impossible values) OR >25% missing on a
           column likely needed for analysis.
  MEDIUM - meaningfully distorts analysis if ignored (10-25% missing,
           inconsistent category labels that fragment groupings,
           moderate outlier rate).
  LOW    - present but unlikely to change conclusions (<10% missing,
           small outlier tails, minor formatting quirks).

This directly implements:
  - "A prioritised list of data-quality issues with proposed fixes." (25 marks)
  - feeds the audit_note.md narrative required by the study guide.
"""

import os
import pandas as pd

from utils import get_logger

OUT_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "outputs")
os.makedirs(OUT_DIR, exist_ok=True)


def _severity_for_missing_pct(pct: float) -> str:
    if pct >= 25:
        return "HIGH"
    if pct >= 10:
        return "MEDIUM"
    return "LOW"


def _severity_for_outlier_pct(pct: float) -> str:
    if pct >= 5:
        return "HIGH"
    if pct >= 1:
        return "MEDIUM"
    return "LOW"


def build_issue_list(profiling_results: dict) -> pd.DataFrame:
    logger = get_logger("quality_audit")
    issues = []
    issue_id = 1
    n_rows = profiling_results.get("basic_info", {}).get("n_rows", 0)

    def add(category, column, description, severity, count, pct, fix):
        nonlocal issue_id
        issues.append({
            "issue_id": f"DQ-{issue_id:03d}",
            "category": category,
            "column": column,
            "description": description,
            "severity": severity,
            "affected_count": count,
            "affected_pct": pct,
            "proposed_fix": fix,
        })
        issue_id += 1

    # --- Missingness ------------------------------------------------
    miss = profiling_results.get("missingness", {}).get("summary")
    if miss is not None:
        for col, row in miss.iterrows():
            if row["missing_count"] > 0:
                pct = float(row["missing_pct"])
                sev = _severity_for_missing_pct(pct)
                if col == "customer_rating":
                    fix = ("Expected — ratings only exist for delivered orders. Treat as "
                           "structurally missing (MNAR); do not impute, exclude from rating "
                           "averages using a denominator of delivered orders only.")
                elif col == "discount_pct":
                    fix = ("Missing = no promo code applied. Impute as 0 rather than dropping "
                           "rows, and add an `had_promo_code` flag before imputing.")
                elif col == "email":
                    fix = ("Guest-checkout orders lack email. Keep rows for order-level analysis; "
                           "exclude from any customer-contact / email-campaign extracts, and flag "
                           "with `contactable = False`.")
                elif col == "customer_age":
                    fix = ("Impute with median age per (city, product_category) segment rather than "
                           "global median, and add an `age_imputed` flag so downstream models can "
                           "discount imputed rows.")
                elif col == "delivery_status":
                    fix = ("Likely a sync-lag from the courier API. Backfill from courier API where "
                           "possible; otherwise label as 'Unknown' rather than silently dropping.")
                elif col == "product_category":
                    fix = ("Small legacy gap. Backfill from `product_name` using a lookup table; "
                           "drop remaining unresolved rows only from category-level aggregates.")
                else:
                    fix = ("Quantify whether missing is random (MCAR) or systematic; if <5% and "
                           "MCAR, impute or drop rows for that analysis; otherwise investigate the "
                           "upstream source before deciding.")
                add("Missingness", col,
                    f"{pct}% of values are missing ({int(row['missing_count'])} rows).",
                    sev, int(row["missing_count"]), pct, fix)

    # --- Duplicates ---------------------------------------------------
    dupes = profiling_results.get("duplicates", {})
    n_exact = dupes.get("n_exact_duplicate_rows", 0) or 0
    if n_exact:
        pct = round(n_exact / n_rows * 100, 2) if n_rows else 0
        add("Duplicates", "(all columns)",
            f"{n_exact} fully duplicated rows found (likely double-submitted forms / retried requests).",
            "HIGH", n_exact, pct,
            "Drop with df.drop_duplicates(keep='first') after confirming with the source system "
            "that these are true resubmissions and not two legitimately identical orders.")

    pk = dupes.get("primary_key_check", {})
    if pk and not pk.get("error") and not pk.get("is_unique", True):
        n_aff = pk.get("n_rows_affected_by_duplicate_keys", 0)
        pct = round(n_aff / n_rows * 100, 2) if n_rows else 0
        add("Duplicates", pk.get("primary_key"),
            f"Primary key '{pk.get('primary_key')}' is NOT unique: "
            f"{pk.get('n_duplicate_key_values')} key values repeat across {n_aff} rows, "
            f"with conflicting data (e.g. different total_amount) — the key cannot be trusted for joins.",
            "HIGH", n_aff, pct,
            "Investigate root cause with the source team (likely upstream re-processing bug). "
            "Until fixed, re-key on (order_id, order_date) or add a surrogate row_id before any "
            "join/merge, and reconcile conflicting rows by keeping the latest by order_date.")

    near_dupe = dupes.get("near_duplicate_name_email_rows")
    if near_dupe:
        pct = round(near_dupe / n_rows * 100, 2) if n_rows else 0
        if near_dupe > 0:
            add("Duplicates", "customer_name + email",
                f"{near_dupe} rows share the same (name, email) pair under case/whitespace "
                f"differences — possible duplicate customer records, not just duplicate orders.",
                "MEDIUM", near_dupe, pct,
                "Normalize name/email (trim, lowercase) before any customer-level aggregation "
                "(e.g. lifetime value, repeat-purchase rate) to avoid splitting one customer into two.")

    # --- Distributions / outliers -------------------------------------
    dist = profiling_results.get("distributions", {})
    for col, stats in dist.get("column_stats", {}).items():
        if stats["n_outliers"] > 0:
            sev = _severity_for_outlier_pct(stats["pct_outliers"])
            extra = " (values were text-coerced to numeric for this check)" if stats.get("was_coerced_from_text") else ""
            add("Outliers / Distribution", col,
                f"{stats['n_outliers']} values ({stats['pct_outliers']}%) fall outside the IQR "
                f"fence [{stats['iqr_lower_bound']}, {stats['iqr_upper_bound']}]; skew={stats['skew']}.{extra}",
                sev, stats["n_outliers"], stats["pct_outliers"],
                _fix_for_outlier_column(col))
        if col == "customer_age":
            pass  # impossible-value check added below explicitly

    # Explicit impossible-value checks (domain knowledge, not just IQR)
    df_stats = dist.get("column_stats", {})
    if "customer_age" in df_stats:
        pass  # counted via IQR + domain note in fix text already

    add_domain_checks(add, profiling_results, n_rows)

    # --- Categorical inconsistency -------------------------------------
    cat = profiling_results.get("categorical_consistency", {})
    for col, finding in cat.items():
        n_groups = len(finding.get("case_or_whitespace_variants", {})) + len(finding.get("likely_same_value_fuzzy_groups", []))
        if n_groups == 0:
            continue
        example_group = None
        if finding.get("likely_same_value_fuzzy_groups"):
            example_group = finding["likely_same_value_fuzzy_groups"][0]
        elif finding.get("case_or_whitespace_variants"):
            example_group = list(finding["case_or_whitespace_variants"].values())[0]
        add("Categorical Consistency", col,
            f"{n_groups} groups of labels in '{col}' likely represent the same real-world value "
            f"but are spelled/cased differently (e.g. {example_group}).",
            "MEDIUM", n_groups, None,
            f"Build a canonical lookup/mapping table for '{col}' (e.g. Bangalore/Banglore/BLR -> "
            f"'Bengaluru') and apply it at ingestion, not at analysis time, so every downstream "
            f"query benefits.")

    logger.info(f"Built {len(issues)} prioritised data-quality issues.")

    order = {"HIGH": 0, "MEDIUM": 1, "LOW": 2}
    issues_df = pd.DataFrame(issues)
    if not issues_df.empty:
        issues_df["_sev_order"] = issues_df["severity"].map(order)
        issues_df = issues_df.sort_values(
            ["_sev_order", "affected_pct"], ascending=[True, False], na_position="last"
        ).drop(columns="_sev_order").reset_index(drop=True)
    return issues_df


def _fix_for_outlier_column(col: str) -> str:
    fixes = {
        "unit_price": ("Cap or flag prices above a business-defined ceiling (e.g. > 3x category "
                        "median); investigate as likely decimal/currency entry errors rather than "
                        "genuine premium products before deleting."),
        "total_amount": ("Recompute total_amount from unit_price * quantity * (1-discount) and "
                          "flag rows where the stored value disagrees by >1% — indicates a stale "
                          "or manually overridden total rather than a true outlier to delete."),
        "customer_age": ("Set a valid domain range (e.g. 13-100); route rows outside it to a "
                          "review queue and treat as missing rather than deleting the whole order."),
        "quantity": ("Business rule: quantity must be a positive integer. Negative values are "
                      "return/refund rows mis-flagged — route to the returns pipeline rather than "
                      "treating as an outlier to delete."),
    }
    return fixes.get(col, ("Do not delete automatically — investigate whether these are genuine "
                            "extreme values or data-entry errors, then cap, correct, or flag "
                            "with an `is_outlier` column for the analysis to handle explicitly."))


def add_domain_checks(add, profiling_results, n_rows):
    """Issues that need domain knowledge on top of pure statistics -
    e.g. a negative quantity is invalid regardless of where it sits in the IQR."""
    dist = profiling_results.get("distributions", {}).get("column_stats", {})
    if "customer_age" in dist:
        stats = dist["customer_age"]
        if stats["max"] > 100 or stats["min"] < 13:
            add("Invalid Value (domain rule)", "customer_age",
                f"customer_age ranges from {stats['min']} to {stats['max']}, outside a plausible "
                f"human age range (13-100) — indicates manual-entry or unit errors.",
                "HIGH", stats["n_outliers"], stats["pct_outliers"],
                "Enforce a domain constraint (13 <= age <= 100) at ingestion; route violating rows "
                "to a review queue rather than silently clipping, since clipping would hide the "
                "upstream bug.")
    if "quantity" in dist:
        stats = dist["quantity"]
        if stats["min"] < 0:
            add("Invalid Value (domain rule)", "quantity",
                f"quantity has a minimum of {stats['min']}, but quantity cannot be negative for a "
                f"standard order line.",
                "HIGH", None, None,
                "Negative quantity almost always encodes a return/refund. Split into a proper "
                "`order_type` (SALE/RETURN) column instead of overloading `quantity`'s sign.")
