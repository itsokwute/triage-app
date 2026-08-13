"""
pipeline.py
Core pipeline logic for the Rural Triage Diagnostic & Reimbursement Estimator.

Built by Nova Agentic

Pipeline stages:
  1. NLM SNOMED CT -> ICD-10-CM mapping (with conditional age/sex rules)
  2. CDC/NCHS ICD-10-CM validation
  3. NBER MS-DRG crosswalk lookup
  4. CMS reimbursement estimation

Replace the sample CSVs in /data with your licensed source files —
column names must match what is documented in README.md.
"""

from pathlib import Path
import pandas as pd

DATA_DIR = Path(__file__).parent / "data"


def load_data():
    """Load the four reference datasets from /data."""
    nlm_df = pd.read_csv(DATA_DIR / "nlm_snomed_icd10_map.csv", dtype=str)
    cdc_df = pd.read_csv(DATA_DIR / "cdc_icd10cm_valid.csv", dtype=str)
    nber_df = pd.read_csv(DATA_DIR / "nber_drg_crosswalk.csv", dtype=str)
    cms_df = pd.read_csv(DATA_DIR / "cms_base_rate.csv", dtype=str)

    # cast numeric columns
    nber_df["relative_weight"] = nber_df["relative_weight"].astype(float)
    nber_df["avg_los"] = nber_df["avg_los"].astype(float)
    cms_df["base_rate"] = cms_df["base_rate"].astype(float)

    return nlm_df, cdc_df, nber_df, cms_df


def _rule_passes(rule: str, age: int, sex: str) -> bool:
    """Evaluate a simple conditional rule string like 'age>=65' or 'sex=F'."""
    rule = (rule or "none").strip().lower()
    if rule in ("", "none"):
        return True
    if rule.startswith("age"):
        op = rule[3:5] if rule[3] in ("<", ">", "=") and rule[4] == "=" else rule[3]
        try:
            if ">=" in rule:
                return age >= int(rule.split(">=")[1])
            if "<=" in rule:
                return age <= int(rule.split("<=")[1])
            if ">" in rule:
                return age > int(rule.split(">")[1])
            if "<" in rule:
                return age < int(rule.split("<")[1])
            if "=" in rule:
                return age == int(rule.split("=")[1])
        except ValueError:
            return False
    if rule.startswith("sex"):
        target = rule.split("=")[-1].strip().upper()
        return sex.strip().upper() == target
    return False


def step1_map_snomed_to_icd10(snomed_codes, age, sex, nlm_df):
    """
    Map each raw SNOMED CT code to a candidate ICD-10-CM code,
    applying conditional age/sex rules when multiple mappings exist.
    Returns a list of result dicts (one per input SNOMED code).
    """
    results = []
    for code in snomed_codes:
        code = code.strip()
        candidates = nlm_df[nlm_df["snomed_code"] == code]
        if candidates.empty:
            results.append({
                "snomed_code": code,
                "snomed_desc": None,
                "icd10_code": None,
                "icd10_desc": None,
                "rule_applied": None,
                "status": "NOT FOUND",
            })
            continue

        matched_row = None
        for _, row in candidates.iterrows():
            if _rule_passes(row["condition_rule"], age, sex):
                matched_row = row
                break

        if matched_row is None:
            matched_row = candidates.iloc[0]

        results.append({
            "snomed_code": code,
            "snomed_desc": matched_row["snomed_desc"],
            "icd10_code": matched_row["icd10_code"],
            "icd10_desc": matched_row["icd10_desc"],
            "rule_applied": matched_row["condition_rule"],
            "status": "MAPPED",
        })
    return results


def step2_validate_icd10(mapped_results, cdc_df):
    """Validate each mapped ICD-10-CM code against the CDC/NCHS valid code set."""
    valid_codes = set(cdc_df["icd10_code"])
    for r in mapped_results:
        if r["icd10_code"] is None:
            r["cdc_valid"] = False
        else:
            r["cdc_valid"] = r["icd10_code"] in valid_codes
    return mapped_results


def step3_lookup_drg(validated_results, nber_df):
    """
    Approximate an MS-DRG for the case using the first valid, mapped ICD-10 code
    as a primary-diagnosis proxy. Returns a single DRG record or None.
    """
    for r in validated_results:
        if r.get("cdc_valid") and r["icd10_code"]:
            match = nber_df[nber_df["icd10_code"] == r["icd10_code"]]
            if not match.empty:
                row = match.iloc[0]
                return {
                    "source_icd10": r["icd10_code"],
                    "ms_drg": row["ms_drg"],
                    "mdc": row["mdc"],
                    "drg_desc": row["drg_desc"],
                    "relative_weight": row["relative_weight"],
                    "avg_los": row["avg_los"],
                }
    return None


def step4_calculate_reimbursement(drg_record, cms_df):
    """Estimate encounter value = CMS base rate x MS-DRG relative weight."""
    if drg_record is None:
        return None
    base_rate = cms_df.iloc[0]["base_rate"]
    fiscal_year = cms_df.iloc[0]["fiscal_year"]
    estimated_value = round(base_rate * drg_record["relative_weight"], 2)
    return {
        "base_rate": base_rate,
        "fiscal_year": fiscal_year,
        "relative_weight": drg_record["relative_weight"],
        "estimated_encounter_value": estimated_value,
    }


def run_pipeline(snomed_codes, age, sex):
    """Run all four stages end-to-end. Returns a dict of every stage's output."""
    nlm_df, cdc_df, nber_df, cms_df = load_data()

    step1 = step1_map_snomed_to_icd10(snomed_codes, age, sex, nlm_df)
    step2 = step2_validate_icd10(step1, cdc_df)
    step3 = step3_lookup_drg(step2, nber_df)
    step4 = step4_calculate_reimbursement(step3, cms_df)

    return {
        "step1_step2": step2,
        "step3": step3,
        "step4": step4,
    }
