"""
app.py — Rural Triage Diagnostic & Reimbursement Estimator
Built by Nova Agentic

Run locally:  streamlit run app.py
"""

import streamlit as st
from pipeline import run_pipeline

st.set_page_config(
    page_title="Rural Triage & Reimbursement Estimator",
    page_icon="🏥",
    layout="wide",
)

# ---------- Guardrail banner (always visible) ----------
st.warning(
    "⚠️ **For demonstration and workflow-testing purposes only — not for clinical or "
    "billing use.** This app runs on **synthetic/sample reference data**. The DRG "
    "approximation uses the **first valid mapped code as a primary-diagnosis proxy**, "
    "which does not reflect real MS-DRG grouper logic (which considers all diagnoses, "
    "procedures, and complications). Replace `/data` files with licensed NLM, CDC, "
    "NBER, and CMS sources before any real-world use."
)

st.title("🏥 Rural Triage Diagnostic & Reimbursement Estimator")
st.caption(
    "SNOMED CT → ICD-10-CM → MS-DRG → Estimated Encounter Value | "
    "Built by Nova Agentic"
)

# ---------- Sidebar input form ----------
with st.sidebar:
    st.header("Patient Input")
    with st.form("patient_form"):
        age = st.number_input("Age", min_value=0, max_value=120, value=45)
        sex = st.selectbox("Sex", ["F", "M"])
        snomed_input = st.text_area(
            "SNOMED CT Code(s)",
            value="38341003, 73211009",
            help="Comma-separated. Try the sample codes in data/nlm_snomed_icd10_map.csv",
        )
        submitted = st.form_submit_button("Run Pipeline", use_container_width=True)

    st.divider()
    st.subheader("Reference Datasets")
    with st.expander("📘 NLM UMLS SNOMED→ICD-10 Map"):
        st.write("Official conditional mapping rules and code definitions.")
        st.link_button("Open NLM", "https://www.nlm.nih.gov/", use_container_width=True)
    with st.expander("📗 CDC / NCHS ICD-10-CM Code Sets"):
        st.write("Annual valid ICD-10-CM code set used for validation.")
        st.link_button(
            "Open CDC/NCHS", "https://www.cdc.gov/nchs/icd/icd-10-cm.htm",
            use_container_width=True,
        )
    with st.expander("📙 NBER MS-DRG Crosswalk"):
        st.write("MS-DRG relative weights and average length-of-stay file.")
        st.link_button(
            "Open NBER",
            "https://www.nber.org/research/data/ms-drg-relative-weights-and-length-stay-file",
            use_container_width=True,
        )
    with st.expander("📕 CMS Base Rates"):
        st.write("CMS national standardized base payment rates.")
        st.link_button("Open CMS.gov", "https://www.cms.gov/", use_container_width=True)

# ---------- Run pipeline ----------
if submitted:
    codes = [c.strip() for c in snomed_input.split(",") if c.strip()]
    if not codes:
        st.error("Enter at least one SNOMED CT code.")
        st.stop()

    with st.spinner("Running pipeline..."):
        result = run_pipeline(codes, age, sex)

    step12 = result["step1_step2"]
    step3 = result["step3"]
    step4 = result["step4"]

    st.divider()
    st.subheader("Step-by-Step Pipeline")

    # Step 1 & 2
    with st.expander("Step 1 & 2 — SNOMED→ICD-10 Mapping & CDC Validation", expanded=True):
        for r in step12:
            cols = st.columns([1, 2, 1, 2, 1])
            cols[0].markdown(f"**SNOMED**\n\n`{r['snomed_code']}`")
            cols[1].markdown(f"**{r['snomed_desc'] or '—'}**")
            cols[2].markdown(f"**ICD-10**\n\n`{r['icd10_code'] or '—'}`")
            cols[3].markdown(f"{r['icd10_desc'] or '—'}")
            if r["status"] == "NOT FOUND":
                cols[4].error("No map")
            elif r["cdc_valid"]:
                cols[4].success("CDC ✓")
            else:
                cols[4].error("CDC ✗")
            if r["rule_applied"] and r["rule_applied"].lower() != "none":
                st.caption(f"Conditional rule applied: `{r['rule_applied']}` (age={age}, sex={sex})")
            st.markdown("---")

    # Step 3
    with st.expander("Step 3 — NBER MS-DRG Weight Lookup", expanded=True):
        if step3:
            st.write(
                f"Primary-diagnosis proxy used: **{step3['source_icd10']}** "
                "(first valid mapped code)"
            )
            c1, c2, c3 = st.columns(3)
            c1.metric("MS-DRG", step3["ms_drg"])
            c2.metric("MDC", step3["mdc"])
            c3.metric("Relative Weight", f"{step3['relative_weight']:.4f}")
            st.caption(step3["drg_desc"])
        else:
            st.error("No valid ICD-10 code could be matched to a DRG in the crosswalk.")

    # Step 4
    with st.expander("Step 4 — CMS Reimbursement Calculation", expanded=True):
        if step4:
            st.latex(
                r"\text{Estimated Value} = \text{CMS Base Rate} \times \text{Relative Weight}"
            )
            st.write(
                f"${step4['base_rate']:,.2f} × {step4['relative_weight']:.4f} "
                f"(FY {step4['fiscal_year']})"
            )
        else:
            st.error("No DRG available — cannot calculate reimbursement.")

    # ---------- Results dashboard ----------
    st.divider()
    st.subheader("📊 Results Dashboard")
    if step3 and step4:
        d1, d2, d3, d4 = st.columns(4)
        d1.metric("Approximated DRG", step3["ms_drg"])
        d2.metric("Major Diagnostic Category", step3["mdc"])
        d3.metric("Relative Weight", f"{step3['relative_weight']:.4f}")
        d4.metric("Est. Encounter Value", f"${step4['estimated_encounter_value']:,.2f}")
        st.info(f"**DRG description:** {step3['drg_desc']} · Avg LOS: {step3['avg_los']} days")
    else:
        st.warning("Pipeline incomplete — no reimbursement estimate available for this input.")

else:
    st.info("⬅️ Enter patient details in the sidebar and click **Run Pipeline** to begin.")

st.divider()
st.caption("Built by Nova Agentic")
