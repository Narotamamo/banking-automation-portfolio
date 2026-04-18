# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What This Repo Is

A portfolio of banking automation projects targeting the "Banking Automation Specialist" freelance niche (n8n + Python + 14 years banking domain knowledge). The master blueprint is in `bankking-automation-claude.md` — read it for full context on goals, architecture, and acceptance criteria before building anything.

## Project Structure

```
projects/
  banking-report-generator/    # Project A: CSV → formatted report via n8n
  customer-data-validation/    # Project B: deduplication + validation (not yet created)
docs/                          # Case studies and documentation
samples/                       # Sample input/output files for demos
```

Each project under `projects/` should contain:
- `workflow.json` — exported n8n workflow
- `README.md` — setup + usage instructions
- `verify.py` — Python verification script (runs automated checks on output)
- `sample_input.csv` / `sample_output.csv` — test data
- `CASE_STUDY.md` — problem → solution → results narrative

## Common Commands

```bash
# Syntax-check a Python script before running
python3 -m py_compile script.py

# Run a project's verification script
python3 projects/banking-report-generator/verify.py

# Test an n8n webhook locally
curl -X POST https://<your-n8n-webhook-url> -d '{"test": true}'

# Install Python dependencies for validation scripts
pip install pandas fuzzywuzzy validators phonenumbers
```

## Architecture

**Project A — Banking Report Generator**
- Input: CSV file (transactions) via webhook or manual trigger
- n8n pipeline: read → batch (100/batch) → transform → validate → categorize → summarize → output Excel/PDF → email/Drive
- Python: `verify.py` checks file exists, format valid, required columns present, no duplicates, no empty amounts

**Project B — Customer Data Validation & Sync**
- Input: CSV from multiple sources (database export, Google Sheets, uploads)
- n8n pipeline: ingest → validate (email/phone regex) → Python Code node (fuzzy dedup, advanced validation) → standardize → flag → sync + audit log
- Python scripts: modular — `validate.py`, `deduplicate.py`, `standardize.py`

## Verification Script Pattern

All `verify.py` scripts follow the `ReportVerifier` class pattern in `bankking-automation-claude.md` (Part 5.2): each check increments `total_tests`, marks `passed`/`failed`, appends to `errors[]`. Exit code 0 = all pass, exit code 1 = failures found.

## Acceptance Criteria (non-negotiable)

- No hardcoded values — all configurable
- Same input must produce same output (deterministic)
- Errors must be logged, never swallowed silently
- Verification script must pass 100% before a project is "portfolio-ready"

## WAT Framework

This repo follows the WAT (Workflows, Agents, Tools) pattern from global CLAUDE.md:
- `workflows/` — if added, contains Markdown SOPs
- `tools/` — if added, contains Python execution scripts
- `.env` — API keys (gitignored); never store credentials elsewhere
