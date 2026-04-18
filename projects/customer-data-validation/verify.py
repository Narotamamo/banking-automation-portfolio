#!/usr/bin/env python3
"""
Customer Data Validation - Verification Script
Memverifikasi bahwa output pipeline memenuhi acceptance criteria.

Usage:
    python3 verify.py                                   # cek output_clean.csv
    python3 verify.py output_clean.csv sample_input.csv
    python3 verify.py output_clean.csv sample_input.csv output_audit_log.csv

Exit code:
    0 = semua check lulus (production-ready)
    1 = ada check yang gagal
"""

import csv
import re
import sys
from pathlib import Path
from datetime import datetime


REQUIRED_OUTPUT_COLUMNS = {
    "customer_id", "name", "email", "phone", "address", "city",
    "source", "join_date", "status", "issues", "cleaned_at",
    "validation_status", "validation_issues", "duplicate_status",
    "email_valid", "phone_valid",
}
EMAIL_REGEX = re.compile(r"^[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}$")
PHONE_REGEX = re.compile(r"^08\d{8,11}$")


class DataVerifier:
    def __init__(self, output_file: str):
        self.output_file = Path(output_file)
        self.results = {
            "total_tests": 0, "passed": 0, "failed": 0,
            "errors": [], "warnings": [],
        }
        self._rows: list[dict] = []

    def _pass(self, label: str):
        self.results["total_tests"] += 1
        self.results["passed"] += 1
        print(f"  [PASS] {label}")

    def _fail(self, label: str, detail: str):
        self.results["total_tests"] += 1
        self.results["failed"] += 1
        msg = f"{label}: {detail}"
        self.results["errors"].append(msg)
        print(f"  [FAIL] {msg}")

    def _warn(self, label: str, detail: str):
        msg = f"{label}: {detail}"
        self.results["warnings"].append(msg)
        print(f"  [WARN] {msg}")

    def _load_rows(self) -> bool:
        try:
            with open(self.output_file, newline="", encoding="utf-8-sig") as f:
                self._rows = list(csv.DictReader(f))
            return True
        except Exception as e:
            self._fail("Load file", str(e))
            return False

    # ------------------------------------------------------------------
    # Checks
    # ------------------------------------------------------------------

    def check_file_exists(self) -> bool:
        if self.output_file.exists():
            self._pass("File exists")
            return True
        self._fail("File exists", f"Tidak ditemukan: {self.output_file}")
        return False

    def check_not_empty(self):
        size = self.output_file.stat().st_size
        if size > 0:
            self._pass(f"File not empty ({size} bytes)")
        else:
            self._fail("File not empty", "File berukuran 0 bytes")

    def check_valid_csv(self) -> bool:
        ok = self._load_rows()
        if ok:
            self._pass(f"Valid CSV ({len(self._rows)} rows)")
        return ok

    def check_required_columns(self):
        if not self._rows:
            self._fail("Required columns", "Tidak ada rows")
            return
        actual = set(self._rows[0].keys())
        missing = REQUIRED_OUTPUT_COLUMNS - actual
        if not missing:
            self._pass(f"Required columns present ({len(actual)} columns)")
        else:
            self._fail("Required columns", f"Kolom hilang: {missing}")

    def check_no_empty_customer_ids(self):
        empty = [i + 2 for i, r in enumerate(self._rows)
                 if not r.get("customer_id", "").strip()]
        if not empty:
            self._pass("No empty customer IDs")
        else:
            self._fail("No empty customer IDs",
                       f"{len(empty)} row tanpa ID di baris: {empty[:5]}")

    def check_no_exact_duplicate_ids(self):
        ids = [r.get("customer_id", "").strip() for r in self._rows
               if "duplicate_remove" not in r.get("duplicate_status", "")]
        dups = {x for x in ids if ids.count(x) > 1}
        if not dups:
            self._pass("No exact duplicate customer IDs in output")
        else:
            self._fail("No exact duplicates",
                       f"{len(dups)} ID masih duplikat: {list(dups)[:5]}")

    def check_valid_emails_are_valid(self):
        """Records flagged email_valid=yes must actually pass email regex."""
        bad = []
        for i, r in enumerate(self._rows):
            if r.get("email_valid") == "yes":
                email = r.get("email", "").strip().lower()
                if not EMAIL_REGEX.match(email):
                    bad.append((i + 2, email))
        if not bad:
            self._pass("All email_valid=yes records pass email regex")
        else:
            self._fail("Email regex consistency",
                       f"{len(bad)} email ditandai valid tapi format salah: {bad[:3]}")

    def check_valid_phones_are_valid(self):
        """Records flagged phone_valid=yes must match Indonesian mobile pattern."""
        bad = []
        for i, r in enumerate(self._rows):
            if r.get("phone_valid") == "yes":
                phone = r.get("phone", "").strip()
                if not PHONE_REGEX.match(phone):
                    bad.append((i + 2, phone))
        if not bad:
            self._pass("All phone_valid=yes records pass phone regex")
        else:
            self._fail("Phone regex consistency",
                       f"{len(bad)} phone ditandai valid tapi format salah: {bad[:3]}")

    def check_names_title_case(self):
        """Names should be in Title Case (no ALL CAPS or all lowercase 2+ words)."""
        bad = []
        for i, r in enumerate(self._rows):
            name = r.get("name", "").strip()
            if not name:
                continue
            words = name.split()
            if len(words) > 1:
                if name == name.upper():
                    bad.append((i + 2, name, "all_caps"))
                elif name == name.lower():
                    bad.append((i + 2, name, "all_lower"))
        if not bad:
            self._pass("All multi-word names are in Title Case")
        else:
            self._fail("Name case", f"{len(bad)} nama tidak Title Case: {bad[:3]}")

    def check_status_column_populated(self):
        """Every row must have a non-empty validation_status."""
        empty = [i + 2 for i, r in enumerate(self._rows)
                 if not r.get("validation_status", "").strip()]
        if not empty:
            self._pass("All rows have validation_status")
        else:
            self._fail("validation_status populated",
                       f"{len(empty)} row tanpa validation_status: {empty[:5]}")

    def check_cleaned_at_format(self):
        """cleaned_at must be ISO timestamp."""
        pattern = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}")
        bad = [i + 2 for i, r in enumerate(self._rows)
               if not pattern.match(r.get("cleaned_at", ""))]
        if not bad:
            self._pass("cleaned_at timestamps are valid ISO format")
        else:
            self._fail("cleaned_at format",
                       f"{len(bad)} timestamp tidak valid: baris {bad[:5]}")

    def check_row_reduction(self, input_file: str = None):
        """Output should have fewer rows than input (dupes removed)."""
        if not input_file:
            return
        try:
            with open(input_file, newline="", encoding="utf-8") as f:
                input_count = sum(1 for _ in csv.DictReader(f))
            output_count = len(self._rows)
            if output_count < input_count:
                removed = input_count - output_count
                self._pass(f"Row count reduced: {input_count} → {output_count} "
                           f"({removed} records removed)")
            else:
                self._warn("Row count",
                           f"Output ({output_count}) >= input ({input_count}). "
                           "Pastikan duplikat sudah dihapus.")
        except FileNotFoundError:
            self._warn("Row count", f"Input file tidak ditemukan: {input_file}")

    def check_audit_log(self, audit_file: str = None):
        """Audit log harus ada dan berisi semua records dari input."""
        if not audit_file:
            return
        audit_path = Path(audit_file)
        if not audit_path.exists():
            self._fail("Audit log exists", f"Tidak ditemukan: {audit_file}")
            return
        with open(audit_path, newline="", encoding="utf-8-sig") as f:
            audit_rows = list(csv.DictReader(f))
        if len(audit_rows) > 0:
            self._pass(f"Audit log exists with {len(audit_rows)} records")
        else:
            self._fail("Audit log", "Audit log kosong")

    def check_invalid_records_flagged(self):
        """Records with known bad data must NOT appear as validation_status=valid."""
        false_valid = []
        for i, r in enumerate(self._rows):
            email = r.get("email", "").strip().lower()
            phone = r.get("phone", "").strip()
            status = r.get("validation_status", "")

            has_bad_email = "@" not in email and email  # email present but no @
            has_bad_phone = bool(re.search(r"[a-zA-Z@]", phone)) if phone else False

            if (has_bad_email or has_bad_phone) and status == "valid":
                false_valid.append((i + 2, r.get("customer_id", "")))

        if not false_valid:
            self._pass("Invalid records correctly flagged as invalid")
        else:
            self._fail("Invalid flagging",
                       f"{len(false_valid)} records dengan data buruk ditandai valid: {false_valid[:3]}")

    def check_source_distribution(self):
        """Records harus berasal dari minimal 2 source (menandakan multi-source merge berhasil)."""
        sources = {r.get("source", "").strip() for r in self._rows if r.get("source", "").strip()}
        if len(sources) >= 2:
            self._pass(f"Multi-source data present: {sources}")
        else:
            self._warn("Source distribution",
                       f"Hanya {len(sources)} source ditemukan: {sources}")

    # ------------------------------------------------------------------
    # Runner
    # ------------------------------------------------------------------

    def run(self, input_file: str = None, audit_file: str = None) -> bool:
        print(f"\n{'='*55}")
        print(f"  CUSTOMER DATA VALIDATION - VERIFICATION")
        print(f"  File  : {self.output_file}")
        print(f"  Waktu : {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"{'='*55}\n")

        if not self.check_file_exists():
            return self._report()
        self.check_not_empty()
        if not self.check_valid_csv():
            return self._report()

        self.check_required_columns()
        self.check_no_empty_customer_ids()
        self.check_no_exact_duplicate_ids()
        self.check_valid_emails_are_valid()
        self.check_valid_phones_are_valid()
        self.check_names_title_case()
        self.check_status_column_populated()
        self.check_cleaned_at_format()
        self.check_invalid_records_flagged()
        self.check_source_distribution()
        self.check_row_reduction(input_file)
        self.check_audit_log(audit_file)

        return self._report()

    def _report(self) -> bool:
        t = self.results
        rate = (t["passed"] / t["total_tests"] * 100) if t["total_tests"] > 0 else 0

        print(f"\n{'='*55}")
        print(f"  HASIL")
        print(f"{'='*55}")
        print(f"  Total  : {t['total_tests']} checks")
        print(f"  Lulus  : {t['passed']}")
        print(f"  Gagal  : {t['failed']}")
        print(f"  Score  : {rate:.0f}%")

        if t["warnings"]:
            print(f"\n  Peringatan:")
            for w in t["warnings"]:
                print(f"    ! {w}")

        if t["errors"]:
            print(f"\n  Error:")
            for e in t["errors"]:
                print(f"    x {e}")

        print(f"\n{'='*55}")
        success = t["failed"] == 0
        status = "LULUS - Data siap production." if success else "GAGAL - Perbaiki error di atas."
        print(f"  {status}")
        print(f"{'='*55}\n")
        return success


if __name__ == "__main__":
    output_file = sys.argv[1] if len(sys.argv) > 1 else "output_clean.csv"
    input_file = sys.argv[2] if len(sys.argv) > 2 else "sample_input.csv"
    audit_file = sys.argv[3] if len(sys.argv) > 3 else "output_audit_log.csv"

    verifier = DataVerifier(output_file)
    success = verifier.run(input_file=input_file, audit_file=audit_file)
    sys.exit(0 if success else 1)
