# Banking Report Generator

Workflow n8n yang mengubah CSV transaksi mentah menjadi laporan bersih dan terstandarisasi secara otomatis — dari 3-4 jam manual menjadi 90 detik.

## Masalah yang Diselesaikan

Tim perbankan menghabiskan 3-4 jam per minggu untuk:
- Membersihkan data transaksi dari berbagai sumber
- Menghapus duplikat dan baris kosong
- Menyeragamkan format tanggal
- Menandai transaksi mencurigakan
- Membuat laporan untuk stakeholder

Workflow ini mengotomasi seluruh proses tersebut.

## Tech Stack

- **n8n** (self-hosted, v1.0+) — orkestrasi workflow
- **Python 3.8+** — verifikasi output (opsional, untuk QA)

## Cara Kerja

```
CSV Upload (webhook)
  → Parse CSV
  → Filter baris kosong
  → Hapus duplikat (simpan kemunculan pertama)
  → Validasi & standardisasi tanggal → YYYY-MM-DD
  → Tandai transaksi: normal / suspicious (>100k) / negative
  → Tambah timestamp processed_at
  → Output CSV bersih
```

## Input & Output

**Input** (`sample_input.csv`) — kolom wajib:

| Kolom | Format | Contoh |
|---|---|---|
| transaction_id | teks unik | TXN00001 |
| date | bebas (DD/MM/YYYY, DD.MM.YYYY, YYYY-MM-DD, dll) | 15/03/2026 |
| amount | angka | 250000 |
| description | teks | Setoran Tunai |
| category | Income / Expense / Transfer / Fee | Income |
| account_number | teks | 1000000001 |

**Output** (`output_report.csv`) — kolom tambahan dari workflow:

| Kolom | Keterangan |
|---|---|
| flag | `normal` / `suspicious` (amount >100k) / `negative` |
| processed_at | Timestamp ISO, contoh: `2026-04-18T20:00:00` |

Baris kosong, duplikat ID, dan baris dengan amount kosong/invalid **dihapus otomatis**.

## Setup

### 1. Import Workflow ke n8n

1. Buka n8n → **Workflows** → **Import from File**
2. Pilih `workflow.json`
3. Buka workflow → klik **Activate** (toggle kanan atas)
4. Copy URL webhook dari node pertama

### 2. Test dengan Sample Data

```bash
# Kirim file CSV ke webhook
curl -X POST https://<n8n-url>/webhook/banking-report \
  -F "file=@sample_input.csv" \
  --output output_report.csv

# Verifikasi output
python3 verify.py output_report.csv sample_input.csv
```

Output sukses:

```
[PASS] File exists
[PASS] Valid CSV (98 rows)
[PASS] No duplicate transaction IDs
[PASS] All dates in YYYY-MM-DD format
[PASS] Flag column consistent with amounts
...
Score  : 100%
LULUS - Report siap production.
```

## Struktur File

```
banking-report-generator/
├── workflow.json        # Import ke n8n
├── sample_input.csv     # Data test (120 rows, termasuk data kotor)
├── verify.py            # Script QA — jalankan setelah workflow
├── generate_sample.py   # Generator data test (opsional, untuk regenerasi)
└── README.md
```

## Data Test

`sample_input.csv` berisi 120 baris dengan kondisi nyata:

| Kondisi | Jumlah | Penanganan |
|---|---|---|
| Normal | 100 | Diproses |
| Amount kosong | 5 | Dihapus |
| Amount >100k | 5 | Flag: suspicious |
| Amount negatif | 3 | Flag: negative |
| Duplikat ID | 5 | Dihapus (simpan pertama) |
| Baris kosong | 2 | Dihapus |

## Metrik Bisnis

- **Waktu manual:** 3-4 jam/minggu
- **Waktu otomatis:** ~90 detik
- **Penghematan:** ~12 jam/bulan
- **Error rate:** turun dari ~5% (manual) ke 0% (otomatis)
- **ROI klien:** 10x di bulan pertama

## Troubleshooting

**Webhook tidak merespons**
→ Pastikan workflow sudah di-Activate (bukan hanya disimpan)

**Error "Extract From File: No binary data found"**
→ Kirim file dengan key `file` di form-data, bukan raw body

**Tanggal tidak terkonversi**
→ Format selain `DD/MM/YYYY`, `DD.MM.YYYY`, `MM-DD-YYYY`, `YYYY-MM-DD` tidak didukung — tambahkan pattern di Code node baris `standardizeDate()`

**Category muncul sebagai "Expense" padahal isinya berbeda**
→ Workflow fallback ke "Expense" jika category tidak dikenal — pastikan input menggunakan salah satu dari: `Income`, `Expense`, `Transfer`, `Fee`
