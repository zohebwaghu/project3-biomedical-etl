# Biomedical Innovation & Clinical Trial Tracker

**Stack:** Python, SQL, SQLite/PostgreSQL, pandas  
**Period:** June 2022 – August 2023  
**Domain:** Biotechnology Investment, Clinical Trial Pipeline, Health Economics

---

## Overview

An automated ETL pipeline that collects and cleans data from federal and public sources related to biotechnology investments and clinical trials. Python (pandas) is used to evaluate real-world data and scientific findings. Outputs drive statistical summaries used in op-eds and economics/policy analyses.

---

## Data Sources

| Source | Access | Description |
|---|---|---|
| ClinicalTrials.gov API | Public REST | Trial registrations, status, sponsors |
| NIH Reporter API | Public REST | NIH grant awards by institution and disease area |
| SEC EDGAR | Public REST | Biotech company filings, capital raises |
| USASpending.gov | Public REST | Federal contract and grant data |
| FDA Drug Database | openFDA | IND/NDA/BLA application crosswalk |

---

## ETL Architecture

```
[APIs / Public Sources]
        │
        ▼
   extract.py          ← Async HTTP requests, retry logic, pagination
        │
        ▼
  transform.py         ← Schema normalization, deduplication, feature engineering
        │
        ▼
    load.py            ← SQLite (dev) / PostgreSQL (prod), upsert logic
        │
        ▼
biotech_analysis.py    ← pandas analytics → CSV / report outputs
```

---

## Key Features

- Incremental loads with upsert — safe to re-run without duplicating records
- Configurable date ranges via `config.yaml`
- SQL schema with foreign keys linking trials → grants → company filings
- Automated op-ed data pulls: given a drug or disease area, produces a one-page statistical summary

---

## Setup

```bash
pip install requests aiohttp pandas sqlalchemy pyyaml tqdm
```

Initialize the database:

```bash
python pipeline/load.py --init-schema
```

Run a full pipeline refresh:

```bash
python pipeline/extract.py && python pipeline/transform.py && python pipeline/load.py
```

---

## File Structure

```
project3-biomedical-etl/
├── README.md
├── config.yaml
├── pipeline/
│   ├── extract.py       # Data extraction from APIs
│   ├── transform.py     # Cleaning and feature engineering
│   └── load.py          # Database upsert logic
├── analysis/
│   └── biotech_analysis.py  # Analytics and policy summaries
├── schema/
│   └── schema.sql       # Database schema
└── data/
    ├── raw/             # API response cache (gitignored)
    └── processed/       # Analysis-ready tables
```
