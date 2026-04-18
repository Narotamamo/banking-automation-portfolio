#!/usr/bin/env python3
"""
Generate sample transaction data for Banking Report Generator.
Produces sample_input.csv with ~120 rows including intentional data issues.
"""

import csv
import random
from datetime import date, timedelta

random.seed(42)

CATEGORIES = ["Income", "Expense", "Transfer", "Fee"]
DESCRIPTIONS = {
    "Income":   ["Setoran Tunai", "Transfer Masuk", "Bunga Tabungan", "Pembayaran Angsuran"],
    "Expense":  ["Penarikan Tunai", "Pembayaran Tagihan", "Belanja Online", "Pembelian Alat Tulis"],
    "Transfer": ["Transfer ke Rekening Lain", "Transfer Antar Bank", "Transfer ke BPR"],
    "Fee":      ["Biaya Admin Bulanan", "Biaya Transfer", "Biaya Cetak Buku"],
}
ACCOUNTS = [f"10{str(i).zfill(8)}" for i in range(1, 21)]  # 20 unique accounts

start_date = date(2026, 1, 1)


def random_date(as_string_format=None):
    offset = random.randint(0, 107)  # ~3.5 months
    d = start_date + timedelta(days=offset)
    if as_string_format == "slash":
        return d.strftime("%d/%m/%Y")
    elif as_string_format == "dot":
        return d.strftime("%d.%m.%Y")
    elif as_string_format == "us":
        return d.strftime("%m-%d-%Y")
    else:
        return d.strftime("%Y-%m-%d")  # ISO standard


def make_row(txn_id, force_issues=None):
    category = random.choice(CATEGORIES)
    description = random.choice(DESCRIPTIONS[category])
    amount = round(random.uniform(10_000, 500_000), 2)
    account = random.choice(ACCOUNTS)

    # Date format: mostly ISO, some inconsistent
    fmt = random.choices(
        ["iso", "slash", "dot", "us"],
        weights=[70, 15, 10, 5]
    )[0]
    txn_date = random_date(None if fmt == "iso" else fmt)

    row = {
        "transaction_id": txn_id,
        "date": txn_date,
        "amount": amount,
        "description": description,
        "category": category,
        "account_number": account,
        "notes": "",
    }

    if force_issues == "missing_amount":
        row["amount"] = ""
    elif force_issues == "suspicious":
        row["amount"] = round(random.uniform(100_001, 999_999), 2)
    elif force_issues == "negative":
        row["amount"] = round(random.uniform(-50_000, -1_000), 2)

    return row


rows = []

# 100 normal rows
for i in range(1, 101):
    rows.append(make_row(f"TXN{str(i).zfill(5)}"))

# 5 rows with missing amount
for i in range(101, 106):
    rows.append(make_row(f"TXN{str(i).zfill(5)}", force_issues="missing_amount"))

# 5 suspicious transactions (amount > 100k)
for i in range(106, 111):
    rows.append(make_row(f"TXN{str(i).zfill(5)}", force_issues="suspicious"))

# 3 negative amounts
for i in range(111, 114):
    rows.append(make_row(f"TXN{str(i).zfill(5)}", force_issues="negative"))

# 5 duplicate IDs (reuse existing IDs)
for original_id in ["TXN00010", "TXN00025", "TXN00050", "TXN00075", "TXN00090"]:
    dup = make_row(original_id)
    rows.append(dup)

# 2 fully empty rows (simulate blank spreadsheet rows)
rows.append({"transaction_id": "", "date": "", "amount": "", "description": "", "category": "", "account_number": "", "notes": ""})
rows.append({"transaction_id": "", "date": "", "amount": "", "description": "", "category": "", "account_number": "", "notes": ""})

random.shuffle(rows)

output_path = "projects/banking-report-generator/sample_input.csv"
fieldnames = ["transaction_id", "date", "amount", "description", "category", "account_number", "notes"]

with open(output_path, "w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=fieldnames)
    writer.writeheader()
    writer.writerows(rows)

print(f"Generated {len(rows)} rows → {output_path}")
print(f"  Normal rows        : 100")
print(f"  Missing amount     : 5")
print(f"  Suspicious (>100k) : 5")
print(f"  Negative amounts   : 3")
print(f"  Duplicate IDs      : 5")
print(f"  Empty rows         : 2")
print(f"  Total issues       : 20 rows")
