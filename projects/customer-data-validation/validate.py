#!/usr/bin/env python3
"""
Customer Data Validation - Validation Module
Validates email and phone fields, flags records, generates summary report.

Requires: pandas (pip install pandas)
Falls back to csv module if pandas not available.
"""

import csv
import re
import sys
from pathlib import Path
from datetime import datetime


EMAIL_REGEX = re.compile(r"^[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}$")
PHONE_REGEX = re.compile(r"^08\d{8,11}$")


def validate_email(email: str) -> tuple[bool, str]:
    """Returns (is_valid, reason)."""
    if not email or not email.strip():
        return False, "email_missing"
    e = email.strip().lower()
    if "@" not in e:
        return False, "email_missing_at"
    if not EMAIL_REGEX.match(e):
        return False, "email_invalid_format"
    return True, "ok"


def validate_phone(phone: str) -> tuple[bool, str]:
    """Returns (is_valid, reason). Expects normalized 08XXXXXXXXXX format."""
    if not phone or not phone.strip():
        return False, "phone_missing"
    p = re.sub(r"[\s\-\(\)\+]", "", phone.strip())
    if p.startswith("62"):
        p = "0" + p[2:]
    if re.search(r"[a-zA-Z@#$%]", phone):
        return False, "phone_invalid_chars"
    if not p.startswith("08"):
        return False, "phone_wrong_prefix"
    if len(p) < 10:
        return False, "phone_too_short"
    if len(p) > 13:
        return False, "phone_too_long"
    if not PHONE_REGEX.match(p):
        return False, "phone_invalid_format"
    return True, "ok"


def validate_required_fields(row: dict) -> list[str]:
    """Check all mandatory fields are present and non-empty."""
    required = ["customer_id", "name", "email", "phone"]
    missing = [f for f in required if not row.get(f, "").strip()]
    return [f"missing_field_{f}" for f in missing]


def validate_row(row: dict) -> dict:
    """Run all validations on a single customer row. Returns enriched row."""
    issues = []

    field_issues = validate_required_fields(row)
    issues.extend(field_issues)

    email_valid, email_reason = validate_email(row.get("email", ""))
    if not email_valid:
        issues.append(email_reason)

    phone_valid, phone_reason = validate_phone(row.get("phone", ""))
    if not phone_valid:
        issues.append(phone_reason)

    is_valid = len(issues) == 0

    return {
        **row,
        "email_valid": "yes" if email_valid else "no",
        "phone_valid": "yes" if phone_valid else "no",
        "validation_status": "valid" if is_valid else "invalid",
        "validation_issues": "|".join(issues) if issues else "none",
        "validated_at": datetime.now().strftime("%Y-%m-%dT%H:%M:%S"),
    }


def validate_file(input_path: str, output_path: str = None) -> dict:
    """
    Validate all rows in a CSV file.
    Returns summary statistics dict.
    Writes results to output_path if provided.
    """
    input_file = Path(input_path)
    if not input_file.exists():
        raise FileNotFoundError(f"Input file not found: {input_path}")

    results = []
    with open(input_file, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        for row in reader:
            results.append(validate_row(row))

    total = len(results)
    valid = sum(1 for r in results if r["validation_status"] == "valid")
    invalid = total - valid
    email_issues = sum(1 for r in results if r["email_valid"] == "no")
    phone_issues = sum(1 for r in results if r["phone_valid"] == "no")

    if output_path:
        out = Path(output_path)
        fieldnames = list(results[0].keys()) if results else []
        with open(out, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(results)
        print(f"Validation results written to: {out}")

    summary = {
        "total_records": total,
        "valid_records": valid,
        "invalid_records": invalid,
        "email_issues": email_issues,
        "phone_issues": phone_issues,
        "valid_pct": round(valid / total * 100, 1) if total > 0 else 0,
    }

    print(f"\n=== VALIDATION SUMMARY ===")
    print(f"Total records  : {total}")
    print(f"Valid          : {valid} ({summary['valid_pct']}%)")
    print(f"Invalid        : {invalid}")
    print(f"Email issues   : {email_issues}")
    print(f"Phone issues   : {phone_issues}")
    print(f"==========================\n")

    return summary


if __name__ == "__main__":
    input_file = sys.argv[1] if len(sys.argv) > 1 else "sample_input.csv"
    output_file = sys.argv[2] if len(sys.argv) > 2 else "output_validated.csv"
    validate_file(input_file, output_file)
