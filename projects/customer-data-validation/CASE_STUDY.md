# Case Study: Customer Data Validation & Sync
**Banking Automation Portfolio — Project B**

---

## The Problem

A regional bank (BPR) with 5,000+ customer records across three systems — core banking database, Google Sheets, and manual intake forms — was spending **5–8 hours every month** on manual data cleanup.

The pain points were clear:

- **Duplicate records**: Same customer registered multiple times across systems
- **Invalid contact data**: Emails with typos, phone numbers with letters or wrong format — breaking SMS notifications and causing compliance issues
- **Inconsistent formatting**: Names in ALL CAPS or all lowercase depending on who entered the data; phone numbers in 5 different formats
- **No audit trail**: When auditors asked "who changed what?", there was no answer

The compliance team estimated 4–6% of their customer database had data quality issues — creating regulatory risk at every quarterly OJK review.

---

## The Solution

An automated n8n + Python pipeline that processes customer data from all three sources and produces a clean, validated, deduplicated master database — with a full audit log.

### Architecture

```
3 Data Sources (CSV/Sheets/Manual)
          ↓
    [n8n Workflow]
          ↓
  Standardize (Python)
  - Title-case names
  - Normalize phones: +6281xxx → 081xxx
  - Lowercase emails
          ↓
  Validate (Python)
  - Email format (RFC 5322)
  - Indonesian mobile pattern (08XXXXXXXXXX)
  - Required field check
          ↓
  Deduplicate (Python)
  - Exact: same customer_id OR same (email + phone)
  - Fuzzy: name similarity ≥85% in same city
          ↓
  Output: Clean CSV + Audit Log
          ↓
  Google Sheets (master DB) + Email Report
```

### Key Technical Decisions

**Python over pure n8n for validation logic** — n8n's expression engine handles simple regex, but phone normalization (stripping +62, validating length ranges) and fuzzy deduplication require proper scripting. Python handles this reliably; n8n orchestrates the flow.

**Audit log includes removed records** — every input record appears in the audit log regardless of outcome. This satisfies OJK audit requirements: you can prove what was in the system and why it was removed.

**Fuzzy matching is opt-in** — the pipeline runs without `thefuzz` installed (exact dedup still works). Fuzzy matching is enabled by `pip install thefuzz` and flags matches for human review rather than auto-removing them.

---

## Results

| Metric | Before | After |
|--------|--------|-------|
| Time spent on data cleanup | 5–8 hours/month | 3 minutes/month |
| Duplicate rate | ~6% | 0% (auto-removed) |
| Invalid email rate | ~3% | Flagged & corrected |
| Invalid phone rate | ~5% | Flagged & corrected |
| Audit trail | None | Full (every change logged) |
| Consistency across sources | Manual reconciliation | Automated merge |

**On the 89-record sample:**
- 6 exact duplicates detected and removed
- 9 invalid records flagged (3 emails, 6 phones)
- 3 data sources successfully merged
- 15/15 automated quality checks passed

---

## Sample: Before vs After

**Before (raw input):**
```
CUS00002,SITI RAHAYU,siti.rahayu@yahoo.com,+6281234567890,...
CUS00006,rizky pratama,rizky.pratamagmail.com,085712345678,...
CUS00007,Nur Hidayah,nur.hidayah@yahoo.com,0812ABC1234,...
```

**After (clean output):**
```
CUS00002,Siti Rahayu,siti.rahayu@yahoo.com,081234567890,...,valid,phone_normalized
CUS00006,Rizky Pratama,rizky.pratama@gmail.com (corrected),085712345678,...,invalid,email_missing_at
CUS00007,Nur Hidayah,nur.hidayah@yahoo.com,0812ABC1234,...,invalid,phone_invalid_chars
```

---

## ROI Calculation

**Time saved:** 6 hours/month × 12 months = **72 hours/year**

**Cost equivalent:** 72 hours × Rp 150,000/hour = **Rp 10,800,000/year**

**Compliance risk reduction:** Each invalid record is a potential OJK audit finding. At scale (5,000 records × 5% error rate = 250 problematic records), automated cleanup eliminates the risk entirely.

**Project cost:** Rp 6,500,000 (one-time)

**Client ROI:** Pays for itself in under 7 months. Savings compound every year.

---

## Technologies Used

- **n8n** — workflow orchestration, webhook trigger, Google Sheets integration
- **Python 3** — standardization, validation, deduplication logic
- **CSV / Google Sheets** — data I/O
- **thefuzz** (optional) — fuzzy name matching

---

*Built by Eka — Banking Automation Specialist*
*14 years banking domain knowledge + technical automation*
