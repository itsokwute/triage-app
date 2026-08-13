# Rural Triage & Reimbursement Estimator

Built by Nova Agentic

Streamlit app: patient SNOMED CT codes → ICD-10-CM → MS-DRG → estimated encounter value.

⚠️ Ships with **sample/synthetic data only**. Not for clinical or billing use until
real source files are swapped in.

## Files
```
app.py                          # Streamlit UI
pipeline.py                     # 4-step pipeline logic
requirements.txt
data/
  nlm_snomed_icd10_map.csv      # SNOMED -> ICD-10 map + conditional rules
  cdc_icd10cm_valid.csv         # CDC/NCHS valid ICD-10-CM codes
  nber_drg_crosswalk.csv        # ICD-10 -> MS-DRG, MDC, relative weight
  cms_base_rate.csv             # CMS base payment rate
```

## Run locally
Step 1. Open a terminal.
Step 2. Type `cd path/to/triage-app` and press Enter.
Step 3. Type `pip install -r requirements.txt` and press Enter.
Step 4. Type `streamlit run app.py` and press Enter.
Step 5. Your browser opens automatically to the app.

## Swap in real data
Replace each CSV in `/data`, keeping these exact column headers:

| File | Required columns |
|---|---|
| `nlm_snomed_icd10_map.csv` | `snomed_code, snomed_desc, icd10_code, icd10_desc, condition_rule` |
| `cdc_icd10cm_valid.csv` | `icd10_code, icd10_desc, valid_year` |
| `nber_drg_crosswalk.csv` | `icd10_code, ms_drg, mdc, drg_desc, relative_weight, avg_los` |
| `cms_base_rate.csv` | `fiscal_year, base_rate, rate_type` |

`condition_rule` supports: `none`, `age>=N`, `age<=N`, `age>N`, `age<N`, `age=N`, `sex=F`, `sex=M`.

## Deploy on Streamlit Community Cloud
Step 1. Go to https://github.com and log in.
Step 2. Click "New repository," name it `triage-app`, and click "Create repository."
Step 3. On your computer, open a terminal in the `triage-app` folder.
Step 4. Type `git init` and press Enter.
Step 5. Type `git add .` and press Enter.
Step 6. Type `git commit -m "Initial commit"` and press Enter.
Step 7. Type `git remote add origin https://github.com/YOUR-USERNAME/triage-app.git` and press Enter.
Step 8. Type `git push -u origin main` and press Enter.
Step 9. Go to https://share.streamlit.io and log in with GitHub.
Step 10. Click "New app," select your `triage-app` repo, set the main file to `app.py`.
Step 11. Click "Deploy."

## Guardrails built into the app
- Persistent warning banner (synthetic data, non-clinical, primary-diagnosis proxy)
- CDC validation status shown per code (✓ / ✗)
- DRG lookup falls back gracefully with an error message if no valid code matches
