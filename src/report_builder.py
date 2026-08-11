"""
report_builder.py
------------------
Turns the DataProfiler.results dict + the prioritised issues DataFrame
into two human-readable deliverables:

  1. outputs/profiling_report.md  - "A profiling report covering types,
     missingness, distributions and duplicates." (25 marks)
  2. outputs/audit_note.md        - the written audit note the study
     guide's step 6 asks for, referencing the prioritised issue list.
"""

import os
from datetime import datetime

OUT_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "outputs")


def _fmt_pct(x):
    return f"{x:.2f}%" if x is not None else "n/a"


def build_profiling_report(results: dict, issues_df) -> str:
    bi = results.get("basic_info", {})
    miss = results.get("missingness", {})
    dist = results.get("distributions", {})
    dupe = results.get("duplicates", {})
    cat = results.get("categorical_consistency", {})
    failures = results.get("step_failures", [])

    lines = []
    lines.append(f"# Data Profiling Report — {os.path.basename(results.get('source_file',''))}")
    lines.append(f"_Generated {datetime.now().strftime('%Y-%m-%d %H:%M')}_\n")

    lines.append("## 1. Overview & Types (`df.info()` / `df.describe()`)")
    lines.append(f"- **Rows:** {bi.get('n_rows'):,}  |  **Columns:** {bi.get('n_cols')}")
    lines.append("\n**Column dtypes:**\n")
    lines.append("| Column | dtype |")
    lines.append("|---|---|")
    for col, dt in bi.get("dtypes", {}).items():
        lines.append(f"| {col} | {dt} |")

    lines.append("\n**`df.info()` output:**\n```\n" + bi.get("info_text", "") + "```\n")

    lines.append("\n**`df.describe(include='all')` (transposed, key columns):**\n")
    describe = bi.get("describe")
    if describe is not None:
        cols_to_show = [c for c in ["count", "unique", "top", "freq", "mean", "std", "min", "25%", "50%", "75%", "max"]
                         if c in describe.columns]
        lines.append(describe[cols_to_show].round(2).to_markdown())

    lines.append("\n## 2. Missingness")
    lines.append(f"- Overall: **{miss.get('total_missing_cells', 0):,} missing cells** "
                  f"({_fmt_pct(miss.get('pct_missing_overall'))} of all cells)")
    summary = miss.get("summary")
    if summary is not None:
        nonzero = summary[summary["missing_count"] > 0]
        if not nonzero.empty:
            lines.append("\n| Column | Missing count | Missing % |")
            lines.append("|---|---|---|")
            for col, row in nonzero.iterrows():
                lines.append(f"| {col} | {int(row['missing_count'])} | {row['missing_pct']}% |")
        else:
            lines.append("\nNo missing values detected in any column.")
    lines.append("\n_Charts:_ `charts/missingness_by_column.png`, `charts/missingness_pattern_heatmap.png`")

    lines.append("\n## 3. Distributions, Skew & Outliers")
    stats = dist.get("column_stats", {})
    if stats:
        lines.append("\n| Column | Mean | Median | Std | Min | Max | Skew | IQR outliers | % outliers |")
        lines.append("|---|---|---|---|---|---|---|---|---|")
        for col, s in stats.items():
            flag = " (coerced from text)" if s.get("was_coerced_from_text") else ""
            lines.append(f"| {col}{flag} | {s['mean']:.2f} | {s['median']:.2f} | {s['std']:.2f} | "
                          f"{s['min']:.2f} | {s['max']:.2f} | {s['skew']:.2f} | {s['n_outliers']} | {s['pct_outliers']}% |")
        lines.append("\n_Interpretation:_ Skew > 1 or < -1 indicates a meaningfully asymmetric "
                      "distribution (right tail for `unit_price` / `total_amount` here — a small "
                      "number of very high-value orders). IQR outliers are flagged for review, "
                      "**not** automatically deleted — see the prioritised issues list for the "
                      "reasoning per column.")
        lines.append("\n_Charts:_ one `charts/distribution_<column>.png` per numeric column "
                      "(histogram + boxplot side by side).")
    else:
        lines.append("\nNo numeric columns could be profiled.")

    lines.append("\n## 4. Duplicates & Primary-Key Uniqueness")
    lines.append(f"- **Exact duplicate rows:** {dupe.get('n_exact_duplicate_rows', 0)} "
                  f"({dupe.get('n_rows_involved_in_exact_dupes', 0)} rows involved in total)")
    pk = dupe.get("primary_key_check", {})
    if pk.get("error"):
        lines.append(f"- Primary key check skipped: {pk['error']}")
    else:
        status = "✅ UNIQUE" if pk.get("is_unique") else "❌ NOT UNIQUE"
        lines.append(f"- **Primary key `{pk.get('primary_key')}`:** {status} — "
                      f"{pk.get('n_unique_values')} unique values across {pk.get('n_rows')} rows.")
        if not pk.get("is_unique"):
            lines.append(f"  - {pk.get('n_duplicate_key_values')} key values repeat, affecting "
                          f"{pk.get('n_rows_affected_by_duplicate_keys')} rows. "
                          f"Examples: {pk.get('example_duplicate_keys')}")
    if dupe.get("near_duplicate_name_email_rows") is not None:
        lines.append(f"- **Near-duplicate customers** (same name+email, different casing/whitespace): "
                      f"{dupe['near_duplicate_name_email_rows']} rows")
    lines.append("\n_Chart:_ `charts/duplicates_summary.png`")

    lines.append("\n## 5. Inconsistent Categorical Labels")
    if cat:
        for col, finding in cat.items():
            lines.append(f"\n**`{col}`** — {finding['n_unique_raw']} raw unique values")
            for group in finding.get("likely_same_value_fuzzy_groups", []):
                lines.append(f"  - Likely same value: {group}")
            for norm, variants in finding.get("case_or_whitespace_variants", {}).items():
                lines.append(f"  - Case/whitespace variants of '{norm}': {variants}")
    else:
        lines.append("\nNo inconsistent categorical labels detected among low-cardinality columns.")

    lines.append("\n## 6. Prioritised Data-Quality Issues")
    lines.append(f"See `data_quality_issues.csv` for the full machine-readable list "
                 f"({len(issues_df)} issues found: "
                 f"{(issues_df['severity']=='HIGH').sum() if len(issues_df) else 0} HIGH, "
                 f"{(issues_df['severity']=='MEDIUM').sum() if len(issues_df) else 0} MEDIUM, "
                 f"{(issues_df['severity']=='LOW').sum() if len(issues_df) else 0} LOW) "
                 f"and `audit_note.md` for the narrative write-up.")

    if failures:
        lines.append("\n## 7. Pipeline Step Failures (handled gracefully)")
        lines.append("The following analysis steps hit an error and were logged + skipped rather "
                     "than crashing the run (see `pipeline.log` for full tracebacks):\n")
        for f in failures:
            lines.append(f"- **{f['step']}**: {f['error']}")
    else:
        lines.append("\n## 7. Pipeline Step Failures")
        lines.append("None — all profiling steps completed successfully on this run.")

    report = "\n".join(lines)
    path = os.path.join(OUT_DIR, "profiling_report.md")
    with open(path, "w", encoding="utf-8") as f:
      f.write(report)
    return path


def build_audit_note(results: dict, issues_df) -> str:
    n_rows = results.get("basic_info", {}).get("n_rows", 0)
    n_high = int((issues_df["severity"] == "HIGH").sum()) if len(issues_df) else 0
    n_med = int((issues_df["severity"] == "MEDIUM").sum()) if len(issues_df) else 0
    n_low = int((issues_df["severity"] == "LOW").sum()) if len(issues_df) else 0

    lines = []
    lines.append("# Audit Note — Task 2: Pre-Project Data Profiling & Audit")
    lines.append(f"_Dataset: `customer_orders_raw.csv` — {n_rows:,} rows_\n")

    lines.append("## Summary")
    lines.append(f"Profiling surfaced **{len(issues_df)} distinct data-quality issues**: "
                 f"**{n_high} HIGH**, **{n_med} MEDIUM**, **{n_low} LOW** severity. "
                 f"HIGH-severity issues break correctness guarantees (non-unique primary key, "
                 f"exact duplicate rows, impossible domain values) and must be resolved before "
                 f"any downstream analysis. MEDIUM issues will distort aggregates/groupings if "
                 f"ignored (partial missingness, fragmented categories). LOW issues are noted but "
                 f"unlikely to change conclusions.\n")

    lines.append("## Severity rubric used")
    lines.append("- **HIGH** — breaks correctness/uniqueness (duplicate primary key, exact "
                 "duplicate rows, values outside a valid domain range) OR >25% missing on a "
                 "column central to analysis.")
    lines.append("- **MEDIUM** — 10-25% missing, moderate outlier rate (1-5%), or categorical "
                 "labels that fragment groupings (e.g. city names).")
    lines.append("- **LOW** — <10% missing, small outlier tails (<1%), minor formatting quirks.\n")

    lines.append("## Issue-by-issue reasoning (see data_quality_issues.csv for the full table)")
    if len(issues_df):
        for _, row in issues_df.iterrows():
            lines.append(f"\n### {row['issue_id']} · {row['category']} · `{row['column']}` — {row['severity']}")
            lines.append(f"{row['description']}")
            lines.append(f"\n**Proposed fix:** {row['proposed_fix']}")
    else:
        lines.append("\nNo issues were found.")

    lines.append("\n## Answers to the study-guide's brainstorming questions")
    lines.append("**Which quality issues would silently break a later forecast or dashboard?**  "
                 "The non-unique `order_id` primary key is the most dangerous: any join or "
                 "groupby on `order_id` will silently double-count or overwrite rows without "
                 "throwing an error. Inconsistent city labels (`Bangalore`/`Banglore`/`BLR`) would "
                 "silently fragment a 'revenue by city' dashboard into many small slices instead "
                 "of one accurate one — no error, just a quietly wrong chart.\n")
    lines.append("**If a column is 40% null, is it salvageable?**  "
                 "It depends on *why* it's null. `customer_rating` here is ~30% null but that's "
                 "expected (only delivered orders get rated) — it's salvageable as long as the "
                 "denominator for any rate/average is restricted to delivered orders, not all "
                 "orders. A column that's 40% null for no discernible reason (MCAR with no "
                 "explanation) is much riskier to impute and should be flagged for the source "
                 "team rather than silently filled.\n")
    lines.append("**What does 'clean enough' mean for this project's decisions?**  "
                 "Clean enough here means: the primary key is trustworthy for joins, category "
                 "labels are canonicalised before any group-by, and every numeric column used in "
                 "a forecast has its outliers explicitly reviewed (capped/flagged/corrected) "
                 "rather than left to silently skew a mean. It does **not** mean zero missing "
                 "values — some missingness (like `customer_rating`) is structural, not a defect.")

    note = "\n".join(lines)
    path = os.path.join(OUT_DIR, "audit_note.md")
    with open(path, "w", encoding="utf-8") as f:
       f.write(note)
    return path
