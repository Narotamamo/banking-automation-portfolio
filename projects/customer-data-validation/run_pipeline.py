#!/usr/bin/env python3
"""
Customer Data Validation - Full Pipeline
Runs: standardize → validate → deduplicate → write final output + audit log.

Usage:
    python3 run_pipeline.py                              # uses sample_input.csv
    python3 run_pipeline.py path/to/input.csv            # custom input
    python3 run_pipeline.py input.csv output_clean.csv   # custom input + output
"""

import csv
import sys
from pathlib import Path
from datetime import datetime

from standardize import standardize_row
from validate import validate_row
from deduplicate import mark_duplicates


def run_pipeline(input_path: str, output_path: str = "output_clean.csv",
                 audit_path: str = "output_audit_log.csv") -> dict:

    input_file = Path(input_path)
    if not input_file.exists():
        raise FileNotFoundError(f"Input file not found: {input_path}")

    print(f"\n{'='*55}")
    print(f"  CUSTOMER DATA VALIDATION PIPELINE")
    print(f"  Input  : {input_file}")
    print(f"  Waktu  : {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"{'='*55}\n")

    # Step 1 — Load
    with open(input_file, newline="", encoding="utf-8-sig") as f:
        raw_rows = list(csv.DictReader(f))
    print(f"[1/4] Loaded {len(raw_rows)} records from {input_file.name}")

    # Step 2 — Standardize
    standardized = [standardize_row(row) for row in raw_rows]
    print(f"[2/4] Standardization complete")

    # Step 3 — Validate
    validated = [validate_row(row) for row in standardized]
    valid_count = sum(1 for r in validated if r["validation_status"] == "valid")
    invalid_count = len(validated) - valid_count
    print(f"[3/4] Validation complete — valid: {valid_count}, invalid: {invalid_count}")

    # Step 4 — Deduplicate
    tagged, dup_summary = mark_duplicates(validated)
    remove_count = dup_summary["rows_to_remove"]
    review_count = dup_summary["rows_for_review"]
    print(f"[4/4] Deduplication complete — remove: {remove_count}, review: {review_count}")

    # Write clean output (exclude exact duplicates marked for removal)
    clean_rows = [r for r in tagged if "duplicate_remove" not in r.get("duplicate_status", "")]
    out_file = Path(output_path)
    if clean_rows:
        with open(out_file, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(clean_rows[0].keys()))
            writer.writeheader()
            writer.writerows(clean_rows)
    print(f"\nClean output written to  : {out_file} ({len(clean_rows)} records)")

    # Write full audit log (all rows including removed)
    audit_file = Path(audit_path)
    audit_rows = []
    for row in tagged:
        audit_rows.append({
            "customer_id": row.get("customer_id", ""),
            "name": row.get("name", ""),
            "email": row.get("email", ""),
            "phone": row.get("phone", ""),
            "source": row.get("source", ""),
            "validation_status": row.get("validation_status", ""),
            "validation_issues": row.get("validation_issues", ""),
            "duplicate_status": row.get("duplicate_status", ""),
            "issues": row.get("issues", ""),
            "cleaned_at": row.get("cleaned_at", ""),
        })
    with open(audit_file, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(audit_rows[0].keys()))
        writer.writeheader()
        writer.writerows(audit_rows)
    print(f"Audit log written to     : {audit_file} ({len(audit_rows)} records)")

    total = len(raw_rows)
    summary = {
        "total_input": total,
        "valid_records": valid_count,
        "invalid_records": invalid_count,
        "exact_duplicates_removed": remove_count,
        "fuzzy_duplicates_for_review": review_count,
        "clean_output_count": len(clean_rows),
        "email_issues": sum(1 for r in validated if r.get("email_valid") == "no"),
        "phone_issues": sum(1 for r in validated if r.get("phone_valid") == "no"),
    }

    print(f"\n{'='*55}")
    print(f"  RINGKASAN HASIL")
    print(f"{'='*55}")
    print(f"  Input records         : {summary['total_input']}")
    print(f"  Valid records         : {summary['valid_records']}")
    print(f"  Invalid records       : {summary['invalid_records']}")
    print(f"    - Email issues      : {summary['email_issues']}")
    print(f"    - Phone issues      : {summary['phone_issues']}")
    print(f"  Exact dup removed     : {summary['exact_duplicates_removed']}")
    print(f"  Fuzzy dup for review  : {summary['fuzzy_duplicates_for_review']}")
    print(f"  Final clean records   : {summary['clean_output_count']}")
    print(f"{'='*55}\n")

    return summary


if __name__ == "__main__":
    input_file = sys.argv[1] if len(sys.argv) > 1 else "sample_input.csv"
    output_file = sys.argv[2] if len(sys.argv) > 2 else "output_clean.csv"
    run_pipeline(input_file, output_file)
