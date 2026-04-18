#!/usr/bin/env python3
"""
Customer Data Validation - Standardization Module
Normalizes name, phone, email, and date fields to consistent formats.
"""

import re
from datetime import datetime


def standardize_name(name: str) -> tuple[str, list[str]]:
    """
    Normalize name to Title Case. Returns (cleaned_name, issues_found).
    """
    issues = []
    if not name or not name.strip():
        return "", ["name_missing"]

    original = name.strip()

    if original == original.upper() and len(original) > 1:
        issues.append("name_all_caps")
    elif original == original.lower():
        issues.append("name_all_lowercase")

    cleaned = " ".join(word.capitalize() for word in original.split())

    if cleaned != original:
        issues.append(f"name_normalized")

    return cleaned, issues


def standardize_phone(phone: str) -> tuple[str, list[str]]:
    """
    Normalize Indonesian phone number to 08XXXXXXXXXX format.
    Returns (cleaned_phone, issues_found).
    """
    issues = []
    if not phone or not phone.strip():
        return "", ["phone_missing"]

    original = phone.strip()

    # Strip formatting characters
    digits_only = re.sub(r"[\s\-\(\)\+]", "", original)

    # Check for non-digit/non-formatting characters (letters, @, etc.)
    if re.search(r"[a-zA-Z@#$%^&*]", original):
        issues.append("phone_invalid_chars")
        return original, issues

    # Normalize +62 prefix to 0
    if digits_only.startswith("62"):
        digits_only = "0" + digits_only[2:]

    # Validate length (Indonesian mobile: 10-13 digits starting with 08)
    if not digits_only.startswith("0"):
        issues.append("phone_wrong_prefix")
    elif len(digits_only) < 10:
        issues.append("phone_too_short")
    elif len(digits_only) > 13:
        issues.append("phone_too_long")
    elif not digits_only.startswith("08"):
        issues.append("phone_wrong_prefix")

    if not issues:
        issues.append("phone_normalized") if digits_only != original else None
        return digits_only, [i for i in issues if i]

    return digits_only, issues


def standardize_email(email: str) -> tuple[str, list[str]]:
    """
    Normalize email to lowercase and validate basic format.
    Returns (cleaned_email, issues_found).
    """
    issues = []
    if not email or not email.strip():
        return "", ["email_missing"]

    original = email.strip()
    cleaned = original.lower()

    if "@" not in cleaned:
        issues.append("email_missing_at")
        return cleaned, issues

    parts = cleaned.split("@")
    if len(parts) != 2 or not parts[0] or not parts[1]:
        issues.append("email_invalid_format")
        return cleaned, issues

    if "." not in parts[1]:
        issues.append("email_missing_domain_dot")

    if cleaned != original:
        issues.append("email_normalized")

    return cleaned, issues


def standardize_date(date_str: str) -> tuple[str, list[str]]:
    """
    Normalize date to YYYY-MM-DD. Accepts common Indonesian date formats.
    Returns (cleaned_date, issues_found).
    """
    issues = []
    if not date_str or not date_str.strip():
        return "", ["date_missing"]

    s = date_str.strip()
    formats = ["%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%m-%d-%Y", "%d.%m.%Y"]

    for fmt in formats:
        try:
            parsed = datetime.strptime(s, fmt)
            cleaned = parsed.strftime("%Y-%m-%d")
            if cleaned != s:
                issues.append("date_normalized")
            return cleaned, issues
        except ValueError:
            continue

    issues.append("date_unrecognized_format")
    return s, issues


def standardize_city(city: str) -> tuple[str, list[str]]:
    """Title-case city names."""
    issues = []
    if not city or not city.strip():
        return "", ["city_missing"]
    cleaned = city.strip().title()
    if cleaned != city.strip():
        issues.append("city_normalized")
    return cleaned, issues


def standardize_row(row: dict) -> dict:
    """
    Apply all standardization functions to a customer row.
    Returns enriched row with status, issues, and cleaned_at fields.
    """
    all_issues = []

    name, name_issues = standardize_name(row.get("name", ""))
    phone, phone_issues = standardize_phone(row.get("phone", ""))
    email, email_issues = standardize_email(row.get("email", ""))
    join_date, date_issues = standardize_date(row.get("join_date", ""))
    city, city_issues = standardize_city(row.get("city", ""))

    all_issues.extend(name_issues + phone_issues + email_issues + date_issues + city_issues)

    error_keywords = {
        "missing", "invalid", "too_short", "too_long", "wrong_prefix",
        "invalid_chars", "missing_at", "missing_domain_dot", "unrecognized_format"
    }
    has_error = any(
        any(kw in issue for kw in error_keywords)
        for issue in all_issues
    )

    return {
        **row,
        "name": name,
        "phone": phone,
        "email": email,
        "join_date": join_date,
        "city": city,
        "status": "invalid" if has_error else "valid",
        "issues": "|".join(i for i in all_issues if i) if all_issues else "none",
        "cleaned_at": datetime.now().strftime("%Y-%m-%dT%H:%M:%S"),
    }


if __name__ == "__main__":
    test_rows = [
        {"name": "BUDI SANTOSO", "phone": "+6281234567890", "email": "Budi@Gmail.COM",
         "join_date": "15/01/2024", "city": "JAKARTA"},
        {"name": "agus setiawan", "phone": "0812ABC1234", "email": "agus.setiawan@hotmail.com",
         "join_date": "2024-01-20", "city": "bandung"},
        {"name": "Dewi Lestari", "phone": "08121", "email": "dewi@",
         "join_date": "05/03/2024", "city": "Semarang"},
    ]
    for row in test_rows:
        result = standardize_row(row)
        print(f"  {result['name']:<25} status={result['status']:<8} issues={result['issues']}")
