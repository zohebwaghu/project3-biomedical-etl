"""
transform.py
Schema normalization, deduplication, and feature engineering for biomedical ETL.
"""

import json
import logging
from pathlib import Path
import pandas as pd

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger(__name__)

RAW_DIR = Path(__file__).parents[1] / "data" / "raw"
PROCESSED_DIR = Path(__file__).parents[1] / "data" / "processed"
PROCESSED_DIR.mkdir(parents=True, exist_ok=True)


def load_raw(name: str) -> list[dict]:
    with open(RAW_DIR / f"{name}.json") as f:
        return json.load(f)


# ---------------------------------------------------------------------------
# Clinical Trials
# ---------------------------------------------------------------------------

def transform_trials(records: list[dict]) -> pd.DataFrame:
    rows = []
    for study in records:
        proto = study.get("protocolSection", {})
        id_mod = proto.get("identificationModule", {})
        status_mod = proto.get("statusModule", {})
        design_mod = proto.get("designModule", {})
        sponsor_mod = proto.get("sponsorCollaboratorsModule", {})

        rows.append({
            "nct_id":           id_mod.get("nctId"),
            "title":            id_mod.get("briefTitle"),
            "status":           status_mod.get("overallStatus"),
            "start_date":       status_mod.get("startDateStruct", {}).get("date"),
            "completion_date":  status_mod.get("completionDateStruct", {}).get("date"),
            "phase":            "|".join(design_mod.get("phases", [])),
            "study_type":       design_mod.get("studyType"),
            "lead_sponsor":     sponsor_mod.get("leadSponsor", {}).get("name"),
            "sponsor_class":    sponsor_mod.get("leadSponsor", {}).get("class"),
        })

    df = pd.DataFrame(rows).drop_duplicates("nct_id")
    df["start_date"]      = pd.to_datetime(df["start_date"],      errors="coerce")
    df["completion_date"] = pd.to_datetime(df["completion_date"], errors="coerce")
    df["duration_days"]   = (df["completion_date"] - df["start_date"]).dt.days
    return df


# ---------------------------------------------------------------------------
# NIH Grants
# ---------------------------------------------------------------------------

def transform_grants(records: list[dict]) -> pd.DataFrame:
    rows = []
    for g in records:
        rows.append({
            "project_num":    g.get("project_num"),
            "fiscal_year":    g.get("fiscal_year"),
            "award_amount":   g.get("award_amount"),
            "pi_name":        g.get("principal_investigators", [{}])[0].get("full_name", ""),
            "org_name":       g.get("organization", {}).get("org_name"),
            "project_title":  g.get("project_title"),
            "award_type":     g.get("activity_code"),
        })

    df = pd.DataFrame(rows).drop_duplicates("project_num")
    df["award_amount"] = pd.to_numeric(df["award_amount"], errors="coerce")
    return df


# ---------------------------------------------------------------------------
# Federal Contracts
# ---------------------------------------------------------------------------

def transform_contracts(records: list[dict]) -> pd.DataFrame:
    df = pd.DataFrame(records)
    df.columns = [c.lower().replace(" ", "_") for c in df.columns]
    df["award_amount"] = pd.to_numeric(df.get("award_amount", pd.Series()), errors="coerce")
    df["period_of_performance_start_date"] = pd.to_datetime(
        df.get("period_of_performance_start_date", pd.Series()), errors="coerce"
    )
    return df.drop_duplicates("award_id") if "award_id" in df.columns else df


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

TRANSFORMS = {
    "clinical_trials": transform_trials,
    "nih_grants":      transform_grants,
    "federal_contracts": transform_contracts,
}


def run():
    for name, fn in TRANSFORMS.items():
        try:
            records = load_raw(name)
            df = fn(records)
            out = PROCESSED_DIR / f"{name}.csv"
            df.to_csv(out, index=False)
            log.info("Wrote %d rows → %s", len(df), out)
        except FileNotFoundError:
            log.warning("Missing raw file for '%s' — run extract.py first", name)


if __name__ == "__main__":
    run()
