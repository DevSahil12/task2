"""
run_all.py
----------
Single entry point that runs the ENTIRE Task 2 pipeline end to end and
produces every deliverable required by the task brief / study guide:

    python src/run_all.py

Produces, in outputs/:
    profiling_report.md        - types, missingness, distributions, duplicates
    data_quality_issues.csv    - prioritised issues with proposed fixes
    audit_note.md              - written audit narrative
    dashboard.html             - self-contained live/demoable dashboard
    charts/*.png               - every chart referenced above
    pipeline.log               - full run log (proves live execution + error handling)

This script is intentionally the ONLY thing a marker needs to run to
reproduce every number in the report/dashboard from scratch.
"""

import os
import sys
import argparse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from utils import get_logger
from data_profiler import DataProfiler
from quality_audit import build_issue_list
from report_builder import build_profiling_report, build_audit_note
from dashboard_builder import build_dashboard

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_CSV = os.path.join(BASE_DIR, "data", "customer_orders_raw.csv")
OUT_DIR = os.path.join(BASE_DIR, "outputs")


def main():
    parser = argparse.ArgumentParser(description="Run the full data profiling & audit pipeline.")
    parser.add_argument("--csv", default=DEFAULT_CSV, help="Path to input CSV.")
    parser.add_argument("--primary-key", default="order_id", help="Column to check for PK uniqueness.")
    args = parser.parse_args()

    logger = get_logger("run_all")
    os.makedirs(OUT_DIR, exist_ok=True)

    logger.info("=" * 70)
    logger.info("TASK 2 — PRE-PROJECT DATA PROFILING & AUDIT — PIPELINE START")
    logger.info("=" * 70)

    # If the dataset doesn't exist yet, generate it (keeps `run_all.py`
    # runnable standalone / reproducible on a fresh checkout).
    if not os.path.exists(args.csv):
        logger.warning(f"'{args.csv}' not found — generating it now via data/generate_data.py")
        gen_path = os.path.join(BASE_DIR, "data")
        sys.path.insert(0, gen_path)
        import generate_data  # noqa: F401  (executes on import)

    profiler = DataProfiler(args.csv, primary_key=args.primary_key)
    results = profiler.run_all()

    issues_df = build_issue_list(results)
    issues_csv_path = os.path.join(OUT_DIR, "data_quality_issues.csv")
    issues_df.to_csv(issues_csv_path, index=False)
    logger.info(f"Wrote {len(issues_df)} prioritised issues -> {issues_csv_path}")

    report_path = build_profiling_report(results, issues_df)
    logger.info(f"Wrote profiling report -> {report_path}")

    note_path = build_audit_note(results, issues_df)
    logger.info(f"Wrote audit note -> {note_path}")

    dashboard_path = build_dashboard(results, issues_df)
    logger.info(f"Wrote live dashboard -> {dashboard_path}")

    logger.info("-" * 70)
    logger.info("RUN SUMMARY")
    logger.info(f"  Rows profiled:            {results['basic_info'].get('n_rows')}")
    logger.info(f"  Columns:                  {results['basic_info'].get('n_cols')}")
    logger.info(f"  Missing cells:            {results['missingness'].get('total_missing_cells')}")
    logger.info(f"  Exact duplicate rows:     {results['duplicates'].get('n_exact_duplicate_rows')}")
    pk = results["duplicates"].get("primary_key_check", {})
    logger.info(f"  Primary key unique?:      {pk.get('is_unique')}")
    logger.info(f"  Data-quality issues:      {len(issues_df)} "
                f"({(issues_df['severity']=='HIGH').sum()} HIGH, "
                f"{(issues_df['severity']=='MEDIUM').sum()} MEDIUM, "
                f"{(issues_df['severity']=='LOW').sum()} LOW)")
    logger.info(f"  Pipeline step failures:   {len(results.get('step_failures', []))}")
    logger.info("=" * 70)
    logger.info("PIPELINE COMPLETE — open outputs/dashboard.html to view live results")
    logger.info("=" * 70)


if __name__ == "__main__":
    main()
