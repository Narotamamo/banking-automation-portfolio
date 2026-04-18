#!/usr/bin/env python3
"""
Banking Report Generator - Verification Script
Memverifikasi bahwa output workflow n8n memenuhi standar kualitas.

Usage:
    python3 verify.py                          # cek output_report.csv (default)
    python3 verify.py path/to/output.csv       # cek file tertentu

Exit code:
    0 = semua check lulus (production-ready)
    1 = ada check yang gagal
"""

import csv
import sys
import re
from pathlib import Path
from datetime import datetime


VALID_CATEGORIES = {"Income", "Expense", "Transfer", "Fee"}
VALID_FLAGS      = {"normal", "suspicious", "negative"}
REQUIRED_COLUMNS = {"transaction_id", "date", "amount", "description",
                    "category", "account_number", "flag", "processed_at"}
SUSPICIOUS_THRESHOLD = 100_000


class ReportVerifier:
    def __init__(self, output_file: str):
        self.output_file = Path(output_file)
        self.results = {
            "total_tests": 0,
            "passed": 0,
            "failed": 0,
            "errors": [],
            "warnings": [],
        }
        self._rows = []  # cache rows setelah file terbaca

    # ------------------------------------------------------------------
    # Helper internal
    # ------------------------------------------------------------------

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
        """Baca file sekali, simpan ke self._rows. Return False jika gagal."""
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

    def check_file_exists(self):
        """File output harus ada."""
        if self.output_file.exists():
            self._pass("File exists")
            return True
        else:
            self._fail("File exists", f"Tidak ditemukan: {self.output_file}")
            return False

    def check_not_empty(self):
        """File tidak boleh kosong (0 bytes)."""
        size = self.output_file.stat().st_size
        if size > 0:
            self._pass(f"File not empty ({size} bytes)")
        else:
            self._fail("File not empty", "File berukuran 0 bytes")

    def check_valid_csv(self) -> bool:
        """File harus valid CSV dan bisa dibaca."""
        ok = self._load_rows()
        if ok:
            self._pass(f"Valid CSV ({len(self._rows)} rows)")
        return ok

    def check_required_columns(self):
        """Semua kolom wajib harus ada."""
        if not self._rows:
            self._fail("Required columns", "Tidak ada rows untuk dicek")
            return
        actual = set(self._rows[0].keys())
        missing = REQUIRED_COLUMNS - actual
        if not missing:
            self._pass(f"Required columns present ({len(actual)} columns)")
        else:
            self._fail("Required columns", f"Kolom hilang: {missing}")

    def check_no_empty_rows(self):
        """Tidak boleh ada row yang seluruh field-nya kosong."""
        empty = [i + 2 for i, r in enumerate(self._rows)
                 if all(v.strip() == "" for v in r.values())]
        if not empty:
            self._pass("No empty rows")
        else:
            self._fail("No empty rows", f"Ditemukan {len(empty)} row kosong di baris: {empty[:5]}")

    def check_no_duplicate_ids(self):
        """transaction_id tidak boleh duplikat."""
        ids = [r.get("transaction_id", "").strip() for r in self._rows
               if r.get("transaction_id", "").strip()]
        duplicates = {x for x in ids if ids.count(x) > 1}
        if not duplicates:
            self._pass("No duplicate transaction IDs")
        else:
            self._fail("No duplicate IDs",
                       f"Ditemukan {len(duplicates)} ID duplikat: {list(duplicates)[:5]}")

    def check_no_empty_transaction_ids(self):
        """Setiap row harus punya transaction_id."""
        empty = [i + 2 for i, r in enumerate(self._rows)
                 if not r.get("transaction_id", "").strip()]
        if not empty:
            self._pass("No empty transaction IDs")
        else:
            self._fail("No empty transaction IDs",
                       f"{len(empty)} row tanpa ID di baris: {empty[:5]}")

    def check_amounts_numeric(self):
        """Semua field amount harus angka (tidak boleh kosong atau teks)."""
        bad = []
        for i, r in enumerate(self._rows):
            val = r.get("amount", "").strip()
            if not val:
                bad.append((i + 2, "kosong"))
                continue
            try:
                float(val)
            except ValueError:
                bad.append((i + 2, val))
        if not bad:
            self._pass("All amounts are numeric")
        else:
            self._fail("Amounts numeric",
                       f"{len(bad)} amount bermasalah: {bad[:3]}")

    def check_date_format(self):
        """Semua tanggal harus format YYYY-MM-DD (ISO 8601)."""
        pattern = re.compile(r"^\d{4}-\d{2}-\d{2}$")
        bad = []
        for i, r in enumerate(self._rows):
            val = r.get("date", "").strip()
            if not pattern.match(val):
                bad.append((i + 2, val))
        if not bad:
            self._pass("All dates in YYYY-MM-DD format")
        else:
            self._fail("Date format",
                       f"{len(bad)} tanggal tidak standar: {bad[:3]}")

    def check_valid_categories(self):
        """Nilai category harus Income, Expense, Transfer, atau Fee."""
        bad = []
        for i, r in enumerate(self._rows):
            val = r.get("category", "").strip()
            if val not in VALID_CATEGORIES:
                bad.append((i + 2, val))
        if not bad:
            self._pass(f"All categories valid {VALID_CATEGORIES}")
        else:
            self._fail("Valid categories",
                       f"{len(bad)} kategori tidak valid: {bad[:3]}")

    def check_flag_column(self):
        """
        Kolom 'flag' harus terisi dan konsisten dengan amount:
        - amount > 100.000  → suspicious
        - amount < 0        → negative
        - selainnya         → normal
        """
        bad = []
        for i, r in enumerate(self._rows):
            flag   = r.get("flag", "").strip().lower()
            amount_str = r.get("amount", "").strip()

            if flag not in VALID_FLAGS:
                bad.append((i + 2, f"flag='{flag}' tidak valid"))
                continue

            try:
                amount = float(amount_str)
            except ValueError:
                continue  # sudah ditangkap check_amounts_numeric

            if amount > SUSPICIOUS_THRESHOLD and flag != "suspicious":
                bad.append((i + 2, f"amount={amount} seharusnya suspicious, bukan '{flag}'"))
            elif amount < 0 and flag != "negative":
                bad.append((i + 2, f"amount={amount} seharusnya negative, bukan '{flag}'"))
            elif 0 <= amount <= SUSPICIOUS_THRESHOLD and flag != "normal":
                bad.append((i + 2, f"amount={amount} seharusnya normal, bukan '{flag}'"))

        if not bad:
            self._pass("Flag column consistent with amounts")
        else:
            self._fail("Flag consistency", f"{len(bad)} flag tidak konsisten: {bad[:3]}")

    def check_processed_at_format(self):
        """Kolom processed_at harus berisi timestamp ISO (YYYY-MM-DDTHH:MM:SS)."""
        pattern = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}")
        bad = []
        for i, r in enumerate(self._rows):
            val = r.get("processed_at", "").strip()
            if not pattern.match(val):
                bad.append((i + 2, val))
        if not bad:
            self._pass("processed_at format valid")
        else:
            self._fail("processed_at format",
                       f"{len(bad)} timestamp bermasalah: {bad[:3]}")

    def check_row_count(self, input_file: str = None):
        """
        Output harus lebih sedikit dari input (karena row kosong & duplikat dihapus).
        Cek ini bersifat opsional — hanya jalan jika input_file diberikan.
        """
        if not input_file:
            return
        try:
            with open(input_file, newline="", encoding="utf-8") as f:
                input_count = sum(1 for _ in csv.DictReader(f))
            output_count = len(self._rows)
            if output_count < input_count:
                self._pass(f"Row count reduced: {input_count} → {output_count} "
                           f"({input_count - output_count} rows dihapus)")
            else:
                self._warn("Row count",
                           f"Output ({output_count}) >= input ({input_count}). "
                           "Pastikan duplikat dan row kosong sudah dihapus.")
        except FileNotFoundError:
            self._warn("Row count", f"Input file tidak ditemukan: {input_file}")

    def check_summary_stats(self):
        """
        Periksa distribusi kategori — setiap kategori minimal harus ada
        dan tidak ada satu kategori yang mendominasi >90%.
        """
        totals = {c: 0 for c in VALID_CATEGORIES}
        for r in self._rows:
            cat = r.get("category", "").strip()
            if cat in totals:
                totals[cat] += 1

        total = len(self._rows)
        if total == 0:
            self._fail("Summary stats", "Tidak ada rows")
            return

        missing_cats = [c for c, n in totals.items() if n == 0]
        dominant = [(c, n) for c, n in totals.items() if n / total > 0.90]

        if missing_cats:
            self._warn("Summary stats", f"Kategori tidak muncul: {missing_cats}")
        if dominant:
            self._warn("Summary stats",
                       f"Kategori mendominasi >90%: {dominant} — cek logika kategorisasi")
        if not missing_cats and not dominant:
            self._pass(f"Category distribution OK {totals}")

    # ------------------------------------------------------------------
    # Runner
    # ------------------------------------------------------------------

    def run(self, input_file: str = None):
        print(f"\n{'='*55}")
        print(f"  BANKING REPORT - VERIFICATION")
        print(f"  File  : {self.output_file}")
        print(f"  Waktu : {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"{'='*55}\n")

        # Berhenti lebih awal jika file tidak ada atau tidak bisa dibaca
        if not self.check_file_exists():
            return self._report()
        self.check_not_empty()
        if not self.check_valid_csv():
            return self._report()

        # Semua check berikut butuh rows sudah terbaca
        self.check_required_columns()
        self.check_no_empty_rows()
        self.check_no_duplicate_ids()
        self.check_no_empty_transaction_ids()
        self.check_amounts_numeric()
        self.check_date_format()
        self.check_valid_categories()
        self.check_flag_column()
        self.check_processed_at_format()
        self.check_row_count(input_file)
        self.check_summary_stats()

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
        status = "LULUS - Report siap production." if success else "GAGAL - Perbaiki error di atas."
        print(f"  {status}")
        print(f"{'='*55}\n")
        return success


# ----------------------------------------------------------------------
# Entry point
# ----------------------------------------------------------------------

if __name__ == "__main__":
    output_file = sys.argv[1] if len(sys.argv) > 1 else "output_report.csv"
    input_file  = sys.argv[2] if len(sys.argv) > 2 else "sample_input.csv"

    verifier = ReportVerifier(output_file)
    success  = verifier.run(input_file=input_file)
    sys.exit(0 if success else 1)
