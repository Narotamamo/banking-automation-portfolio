#!/usr/bin/env python3
"""
Customer Data Validation - Deduplication Module
Detects exact and fuzzy duplicate customer records.

Exact match   : same customer_id OR same (email + phone)
Fuzzy match   : name similarity >= 85% AND same city (likely same person)

Requires: (none beyond standard library for exact dups)
Optional : pip install thefuzz python-Levenshtein  (enables fuzzy matching)
"""

import csv
import sys
from pathlib import Path
from datetime import datetime


# Try to import fuzzy matching library
try:
    from thefuzz import fuzz
    FUZZY_AVAILABLE = True
except ImportError:
    try:
        from fuzzywuzzy import fuzz
        FUZZY_AVAILABLE = True
    except ImportError:
        FUZZY_AVAILABLE = False


FUZZY_THRESHOLD = 85  # name similarity % to flag as likely duplicate


def _normalize_key(value: str) -> str:
    return value.strip().lower()


def find_exact_duplicates(rows: list[dict]) -> dict[str, list[int]]:
    """
    Find exact duplicates by customer_id and by (email, phone) pair.
    Returns dict mapping duplicate_key → list of row indices.
    """
    id_map: dict[str, list[int]] = {}
    email_phone_map: dict[str, list[int]] = {}

    for i, row in enumerate(rows):
        cid = _normalize_key(row.get("customer_id", ""))
        email = _normalize_key(row.get("email", ""))
        phone = _normalize_key(row.get("phone", ""))

        if cid:
            id_map.setdefault(cid, []).append(i)

        ep_key = f"{email}||{phone}"
        if email and phone:
            email_phone_map.setdefault(ep_key, []).append(i)

    duplicates = {}
    for key, indices in id_map.items():
        if len(indices) > 1:
            duplicates[f"id:{key}"] = indices
    for key, indices in email_phone_map.items():
        if len(indices) > 1:
            duplicates[f"ep:{key}"] = indices

    return duplicates


def find_fuzzy_duplicates(rows: list[dict]) -> list[dict]:
    """
    Find likely duplicates using name similarity + same city.
    Returns list of suspect pairs: {row_a, row_b, similarity, reason}.
    Only runs if thefuzz/fuzzywuzzy is installed.
    """
    if not FUZZY_AVAILABLE:
        print("  [WARN] thefuzz not installed — fuzzy matching skipped.")
        print("         pip install thefuzz python-Levenshtein")
        return []

    suspects = []
    names = [(i, row.get("name", "").strip(), row.get("city", "").strip())
             for i, row in enumerate(rows)]

    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            idx_a, name_a, city_a = names[i]
            idx_b, name_b, city_b = names[j]

            if not name_a or not name_b:
                continue

            similarity = fuzz.token_sort_ratio(name_a.lower(), name_b.lower())
            same_city = city_a.lower() == city_b.lower()

            if similarity >= FUZZY_THRESHOLD and same_city:
                suspects.append({
                    "row_a": idx_a,
                    "row_b": idx_b,
                    "name_a": name_a,
                    "name_b": name_b,
                    "city": city_a,
                    "similarity": similarity,
                    "reason": "fuzzy_name_same_city",
                })

    return suspects


def mark_duplicates(rows: list[dict]) -> tuple[list[dict], dict]:
    """
    Tag each row with duplicate_status and duplicate_group.
    Returns (tagged_rows, summary).
    """
    exact_dups = find_exact_duplicates(rows)
    fuzzy_dups = find_fuzzy_duplicates(rows)

    # Track which indices are flagged
    exact_flagged: dict[int, str] = {}
    for group_key, indices in exact_dups.items():
        for rank, idx in enumerate(indices):
            tag = "duplicate_keep" if rank == 0 else "duplicate_remove"
            exact_flagged[idx] = f"{tag}|{group_key}"

    fuzzy_flagged: dict[int, str] = {}
    for pair in fuzzy_dups:
        a, b = pair["row_a"], pair["row_b"]
        if a not in exact_flagged and b not in exact_flagged:
            fuzzy_flagged[a] = f"fuzzy_review|pair_with_row_{b}"
            fuzzy_flagged[b] = f"fuzzy_review|pair_with_row_{a}"

    tagged = []
    for i, row in enumerate(rows):
        if i in exact_flagged:
            dup_status = exact_flagged[i]
        elif i in fuzzy_flagged:
            dup_status = fuzzy_flagged[i]
        else:
            dup_status = "unique"

        tagged.append({**row, "duplicate_status": dup_status})

    summary = {
        "total": len(rows),
        "exact_dup_groups": len(exact_dups),
        "exact_dup_rows": len(exact_flagged),
        "fuzzy_suspect_pairs": len(fuzzy_dups),
        "fuzzy_flagged_rows": len(fuzzy_flagged),
        "rows_to_remove": sum(1 for s in exact_flagged.values() if "remove" in s),
        "rows_for_review": len(fuzzy_flagged),
        "unique_rows": len(rows) - len(exact_flagged) - len(fuzzy_flagged),
    }

    return tagged, summary


def deduplicate_file(input_path: str, output_path: str = None) -> dict:
    """Load CSV, detect duplicates, write tagged output. Returns summary."""
    input_file = Path(input_path)
    if not input_file.exists():
        raise FileNotFoundError(f"Input file not found: {input_path}")

    rows = []
    with open(input_file, newline="", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))

    tagged_rows, summary = mark_duplicates(rows)

    if output_path:
        out = Path(output_path)
        fieldnames = list(tagged_rows[0].keys()) if tagged_rows else []
        with open(out, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(tagged_rows)
        print(f"Deduplication results written to: {out}")

    print(f"\n=== DEDUPLICATION SUMMARY ===")
    print(f"Total records       : {summary['total']}")
    print(f"Exact dup groups    : {summary['exact_dup_groups']}")
    print(f"Exact rows flagged  : {summary['exact_dup_rows']}")
    print(f"Fuzzy suspect pairs : {summary['fuzzy_suspect_pairs']}")
    print(f"Rows to auto-remove : {summary['rows_to_remove']}")
    print(f"Rows for review     : {summary['rows_for_review']}")
    print(f"Unique rows         : {summary['unique_rows']}")
    print(f"=============================\n")

    return summary


if __name__ == "__main__":
    input_file = sys.argv[1] if len(sys.argv) > 1 else "sample_input.csv"
    output_file = sys.argv[2] if len(sys.argv) > 2 else "output_deduplicated.csv"
    deduplicate_file(input_file, output_file)
