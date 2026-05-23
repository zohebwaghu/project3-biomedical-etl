"""
extract.py
Async ETL extraction from ClinicalTrials.gov, NIH Reporter, and USASpending APIs.
"""

import asyncio
import json
import logging
import time
from pathlib import Path
import aiohttp
import requests

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger(__name__)

RAW_DIR = Path(__file__).parents[1] / "data" / "raw"
RAW_DIR.mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------------------------------
# ClinicalTrials.gov v2 API
# ---------------------------------------------------------------------------

CT_BASE = "https://clinicaltrials.gov/api/v2"


def fetch_clinical_trials(
    condition: str = "cancer",
    sponsor_type: str = "INDUSTRY",
    max_studies: int = 1000,
) -> list[dict]:
    """
    Fetch trial records matching a condition and sponsor type.
    """
    results = []
    page_token = None

    while len(results) < max_studies:
        params = {
            "query.cond": condition,
            "query.sptype": sponsor_type,
            "pageSize": min(100, max_studies - len(results)),
            "format": "json",
        }
        if page_token:
            params["pageToken"] = page_token

        resp = requests.get(f"{CT_BASE}/studies", params=params, timeout=30)
        resp.raise_for_status()
        data = resp.json()

        studies = data.get("studies", [])
        results.extend(studies)
        log.info("ClinicalTrials: fetched %d / %d", len(results), max_studies)

        page_token = data.get("nextPageToken")
        if not page_token:
            break

        time.sleep(0.3)

    return results


# ---------------------------------------------------------------------------
# NIH Reporter API
# ---------------------------------------------------------------------------

NIH_BASE = "https://api.reporter.nih.gov/v2"


def fetch_nih_grants(fiscal_years: list[int], limit: int = 500) -> list[dict]:
    """
    Fetch NIH awards for specified fiscal years.
    """
    payload = {
        "criteria": {"fiscal_years": fiscal_years, "award_types": ["R01", "R21", "U01", "P01"]},
        "offset": 0,
        "limit": min(limit, 500),
        "sort_field": "fiscal_year",
        "sort_order": "desc",
    }
    resp = requests.post(f"{NIH_BASE}/projects/search", json=payload, timeout=60)
    resp.raise_for_status()
    return resp.json().get("results", [])


# ---------------------------------------------------------------------------
# USASpending.gov API
# ---------------------------------------------------------------------------

USA_BASE = "https://api.usaspending.gov/api/v2"


def fetch_biotech_contracts(keyword: str = "biotechnology", limit: int = 100) -> list[dict]:
    """
    Fetch federal contracts matching a keyword.
    """
    payload = {
        "filters": {
            "keywords": [keyword],
            "award_type_codes": ["A", "B", "C", "D"],  # Contract types
        },
        "fields": [
            "Award ID", "Recipient Name", "Award Amount",
            "Awarding Agency", "Period of Performance Start Date",
        ],
        "page": 1,
        "limit": limit,
        "sort": "Award Amount",
        "order": "desc",
    }
    resp = requests.post(f"{USA_BASE}/search/spending_by_award/", json=payload, timeout=30)
    resp.raise_for_status()
    return resp.json().get("results", [])


# ---------------------------------------------------------------------------
# Save helpers
# ---------------------------------------------------------------------------

def save(name: str, records: list[dict]) -> None:
    path = RAW_DIR / f"{name}.json"
    with open(path, "w") as f:
        json.dump(records, f, indent=2)
    log.info("Saved %d records → %s", len(records), path)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def run():
    trials = fetch_clinical_trials(condition="oncology", max_studies=500)
    save("clinical_trials", trials)

    grants = fetch_nih_grants(fiscal_years=[2022, 2023])
    save("nih_grants", grants)

    contracts = fetch_biotech_contracts(keyword="biotechnology", limit=200)
    save("federal_contracts", contracts)


if __name__ == "__main__":
    run()
