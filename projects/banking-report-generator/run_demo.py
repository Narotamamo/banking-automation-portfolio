#!/usr/bin/env python3
"""
Banking Report Generator - Demo Runner
=======================================
Simulasi alur kerja klien:
  1. Upload CSV transaksi ke webhook
  2. Terima laporan bersih dari n8n
  3. Verifikasi kualitas output secara otomatis
  4. Tampilkan ringkasan hasil

Usage:
    python3 run_demo.py                          # pakai sample_input.csv
    python3 run_demo.py path/to/your_data.csv    # pakai file sendiri
"""

import sys
import subprocess
import urllib.request
import urllib.error
import os
import ssl
import time
from pathlib import Path
from datetime import datetime

# ============================================================
# KONFIGURASI — sesuaikan jika webhook URL berubah
# ============================================================
WEBHOOK_URL  = "https://n8n-naro-n8n.xmujlx.easypanel.host/webhook/banking-report"
OUTPUT_FILE  = "output_report.csv"
VERIFY_SCRIPT = Path(__file__).parent / "verify.py"

# ============================================================
# HELPER
# ============================================================

def print_header():
    print()
    print("=" * 55)
    print("  BANKING REPORT GENERATOR — DEMO")
    print(f"  {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 55)

def print_step(n, total, msg):
    print(f"\n[{n}/{total}] {msg}")

def print_ok(msg):
    print(f"         OK  {msg}")

def print_fail(msg):
    print(f"       FAIL  {msg}")

def send_to_webhook(input_csv: str, output_csv: str) -> bool:
    """Kirim file CSV ke webhook n8n menggunakan curl (menghindari SSL issue Python 3.14)."""
    result = subprocess.run(
        [
            "curl", "-s", "-X", "POST",
            WEBHOOK_URL,
            "-F", f"file=@{input_csv}",
            "--output", output_csv,
            "-w", "%{http_code}|%{size_download}",
        ],
        capture_output=True,
        text=True,
    )

    if result.returncode != 0:
        print_fail(f"curl error: {result.stderr.strip()}")
        return False

    # curl -w menambahkan status code di akhir stdout
    output = result.stdout.strip()
    parts  = output.split("|")
    if len(parts) == 2:
        http_code   = parts[0]
        size_bytes  = int(parts[1])
    else:
        http_code, size_bytes = "???", 0

    if http_code == "200" and size_bytes > 0:
        print_ok(f"HTTP {http_code} — {size_bytes:,} bytes diterima")
        return True
    else:
        print_fail(f"HTTP {http_code} — {size_bytes} bytes (kemungkinan workflow error)")
        return False

def count_rows(csv_file: str) -> int:
    try:
        with open(csv_file, encoding="utf-8-sig") as f:
            return sum(1 for _ in f) - 1  # minus header
    except Exception:
        return 0

def run_verify(output_csv: str, input_csv: str) -> bool:
    result = subprocess.run(
        ["python3", str(VERIFY_SCRIPT), output_csv, input_csv],
        capture_output=False,
    )
    return result.returncode == 0

# ============================================================
# MAIN
# ============================================================

def main():
    print_header()

    # Tentukan input file
    input_csv = sys.argv[1] if len(sys.argv) > 1 else str(
        Path(__file__).parent / "sample_input.csv"
    )

    if not Path(input_csv).exists():
        print(f"\n  ERROR: File tidak ditemukan → {input_csv}")
        sys.exit(1)

    input_rows = count_rows(input_csv)
    output_csv = str(Path(__file__).parent / OUTPUT_FILE)

    print(f"\n  Input  : {input_csv}")
    print(f"  Rows   : {input_rows} baris")
    print(f"  Output : {output_csv}")
    print(f"  Webhook: {WEBHOOK_URL}")

    TOTAL_STEPS = 3

    # ----------------------------------------------------------
    # STEP 1: Kirim ke webhook
    # ----------------------------------------------------------
    print_step(1, TOTAL_STEPS, "Mengirim CSV ke n8n webhook...")
    start = time.time()
    ok = send_to_webhook(input_csv, output_csv)
    elapsed = time.time() - start

    if not ok:
        print("\n  Demo berhenti — workflow tidak menghasilkan output.")
        sys.exit(1)

    print_ok(f"Selesai dalam {elapsed:.1f} detik")

    # ----------------------------------------------------------
    # STEP 2: Hitung hasil
    # ----------------------------------------------------------
    print_step(2, TOTAL_STEPS, "Membaca hasil output...")
    output_rows = count_rows(output_csv)
    removed     = input_rows - output_rows

    print_ok(f"Input  : {input_rows} baris")
    print_ok(f"Output : {output_rows} baris")
    print_ok(f"Dihapus: {removed} baris (duplikat, kosong, invalid)")

    # ----------------------------------------------------------
    # STEP 3: Verifikasi kualitas
    # ----------------------------------------------------------
    print_step(3, TOTAL_STEPS, "Menjalankan verifikasi kualitas (14 checks)...")
    print()

    verify_ok = run_verify(output_csv, input_csv)

    # ----------------------------------------------------------
    # RINGKASAN AKHIR
    # ----------------------------------------------------------
    print("=" * 55)
    print("  RINGKASAN DEMO")
    print("=" * 55)
    print(f"  Waktu proses : {elapsed:.1f} detik")
    print(f"  Baris masuk  : {input_rows}")
    print(f"  Baris keluar : {output_rows} (bersih)")
    print(f"  Dihapus      : {removed}")
    print(f"  Verifikasi   : {'LULUS (14/14)' if verify_ok else 'GAGAL'}")
    print()
    if verify_ok:
        print("  Output siap digunakan.")
    else:
        print("  Cek error di atas sebelum digunakan.")
    print("=" * 55)
    print()

    sys.exit(0 if verify_ok else 1)


if __name__ == "__main__":
    main()
