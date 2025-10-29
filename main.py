# smart_loan_risk_advisor_submit.py
# Run: streamlit run smart_loan_risk_advisor_submit.py

import streamlit as st
import pandas as pd
import plotly.graph_objects as go

st.set_page_config(page_title="Smart Loan Risk Advisor", page_icon="💰", layout="centered")
st.title("💰 Smart Loan Risk Advisor")
st.write("Fill the form and click **Calculate Risk** to get the probability (Naïve-Bayes style).")

# ---------------------------
# Helper: map sliders/inputs to likelihood multipliers
# ---------------------------
def credit_score_multiplier_for_approved(score):
    if score >= 800:
        return 0.95
    if score >= 700:
        return 0.85
    if score >= 600:
        return 0.6
    return 0.3

def credit_score_multiplier_for_rejected(score):
    # higher score -> lower likelihood of rejection
    if score >= 800:
        return 0.05
    if score >= 700:
        return 0.15
    if score >= 600:
        return 0.4
    return 0.7

def income_loan_ratio_multiplier_for_approved(ratio):
    # ratio = income / loan_amount
    if ratio >= 0.3:
        return 0.95
    if ratio >= 0.15:
        return 0.8
    if ratio >= 0.08:
        return 0.5
    return 0.25

def income_loan_ratio_multiplier_for_rejected(ratio):
    if ratio >= 0.3:
        return 0.05
    if ratio >= 0.15:
        return 0.2
    if ratio >= 0.08:
        return 0.5
    return 0.75

# ---------------------------
# Input form: user must submit
# ---------------------------
with st.form("loan_form"):
    st.subheader("Applicant details")
    income = st.slider("Applicant Monthly Income (₹)", 10000, 200000, 50000, step=5000)
    loan_amount = st.slider("Requested Loan Amount (₹)", 50000, 2000000, 500000, step=50000)
    credit_score = st.slider("Credit Score (300–900)", 300, 900, 700, step=1)
    employment_type = st.selectbox("Employment Type", ["Salaried", "Self-employed"])
    existing_loans = st.radio("Any Existing Loans?", ["No", "Yes"])
    property_ownership = st.radio("Property Ownership", ["Own", "Rent"])
    dependents = st.selectbox("Number of Dependents", [0, 1, 2, 3, "3+"])

    st.markdown("----")
    prior_slider = st.slider("Prior approval probability (P(Approval))", 0.0, 1.0, 0.6, step=0.05)
    submit = st.form_submit_button("🔎 Calculate Risk")

# ---------------------------
# Do calculation ONLY after submit
# ---------------------------
if submit:
    # Basic priors
    P_approved = float(prior_slider)
    P_rejected = 1.0 - P_approved

    # Compute simple likelihood multipliers for Approval and Rejection
    # Start neutral at 1.0, multiply by factor for each evidence (Naïve-Bayes style)
    L_a = 1.0
    L_r = 1.0
    breakdown = []

    # Credit score effect
    ca = credit_score_multiplier_for_approved(credit_score)
    cr = credit_score_multiplier_for_rejected(credit_score)
    L_a *= ca
    L_r *= cr
    breakdown.append(("Credit score", ca, cr))

    # Income / loan ratio effect
    ratio = income / max(1, loan_amount)  # avoid div-by-zero
    ia = income_loan_ratio_multiplier_for_approved(ratio)
    ir = income_loan_ratio_multiplier_for_rejected(ratio)
    L_a *= ia
    L_r *= ir
    breakdown.append(("Income/Loan ratio", ia, ir))

    # Employment
    if employment_type == "Salaried":
        ea, er = 0.9, 0.4
    else:
        ea, er = 0.6, 0.7
    L_a *= ea
    L_r *= er
    breakdown.append(("Employment (Salaried/Self-employed)", ea, er))

    # Existing loans
    if existing_loans == "No":
        la, lr = 0.85, 0.3
    else:
        la, lr = 0.5, 0.8
    L_a *= la
    L_r *= lr
    breakdown.append(("Existing loans (No/Yes)", la, lr))

    # Property ownership
    if property_ownership == "Own":
        pa, pr = 0.9, 0.4
    else:
        pa, pr = 0.6, 0.8
    L_a *= pa
    L_r *= pr
    breakdown.append(("Property (Own/Rent)", pa, pr))

    # Dependents
    if dependents in [2, 3, "3+"]:
        da, dr = 0.7, 0.8
    else:
        da, dr = 0.9, 0.4
    L_a *= da
    L_r *= dr
    breakdown.append(("Dependents", da, dr))

    # Numerator terms for Bayes
    numerator_a = L_a * P_approved
    numerator_r = L_r * P_rejected

    # Normalizing constant (evidence)
    evidence = numerator_a + numerator_r
    # avoid division by zero
    if evidence == 0:
        st.error("Calculation produced zero evidence (check input/prior). Try changing prior.")
    else:
        P_approval_posterior = numerator_a / evidence
        P_reject_posterior = numerator_r / evidence

        # Display main results
        st.subheader("📊 Result")
        st.metric("Loan Approval Probability", f"{P_approval_posterior*100:.2f}%")
        st.metric("Loan Rejection Probability", f"{P_reject_posterior*100:.2f}%")

        # Risk label + advice
        if P_approval_posterior >= 0.75:
            st.success("🟢 Low Risk — High chance of approval")
            advice = "Good profile. Keep your credit and repayment history strong."
        elif P_approval_posterior >= 0.5:
            st.warning("🟡 Moderate Risk — Approval possible with improvements")
            advice = "Consider lowering the requested amount or improving credit score."
        else:
            st.error("🔴 High Risk — Approval unlikely")
            advice = "Consider repaying existing loans and improving credit before applying."

        st.write("**Advice:**", advice)

        # Plotly interactive bar (updates when computed)
        fig = go.Figure(data=[
            go.Bar(x=["Approval"], y=[P_approval_posterior]),
            go.Bar(x=["Rejection"], y=[P_reject_posterior])
        ])
        fig.update_layout(
            title="Approval vs Rejection Probability",
            yaxis=dict(title="Probability", range=[0, 1]),
            xaxis=dict(title="Outcome")
        )
        st.plotly_chart(fig, use_container_width=True)

        # Breakdown table (what factors multiplied)
        df_break = pd.DataFrame(breakdown, columns=["Factor", "Likelihood if Approved", "Likelihood if Rejected"])
        st.subheader("🔍 Factor contribution (likelihood multipliers)")
        st.dataframe(df_break)

        # Show user's raw inputs and computed intermediate values
        st.subheader("🧾 Inputs & Internals")
        internals = {
            "Income (₹)": income,
            "Loan amount (₹)": loan_amount,
            "Income/Loan ratio": round(ratio, 4),
            "Credit score": credit_score,
            "Employment": employment_type,
            "Existing loans": existing_loans,
            "Property": property_ownership,
            "Dependents": str(dependents),
            "Prior P(Approval)": P_approved,
            "L(Evidence|Approved) (product)": round(L_a, 6),
            "L(Evidence|Rejected) (product)": round(L_r, 6),
        }
        st.json(internals)

        # Downloadable summary report
        report_text = f"""Smart Loan Risk Advisor - Report
--------------------------------
Inputs:
- Income: ₹{income}
- Loan Amount: ₹{loan_amount}
- Income/Loan ratio: {ratio:.4f}
- Credit Score: {credit_score}
- Employment: {employment_type}
- Existing loans: {existing_loans}
- Property: {property_ownership}
- Dependents: {dependents}
- Prior Approval Probability: {P_approved:.2f}

Results:
- Posterior Approval Probability: {P_approval_posterior*100:.2f}%
- Posterior Rejection Probability: {P_reject_posterior*100:.2f}%
- Risk Level: {"Low" if P_approval_posterior>=0.75 else "Moderate" if P_approval_posterior>=0.5 else "High"}

Advice:
{advice}

Factor multipliers (Approval, Rejection):
"""
        for f, a_mul, r_mul in breakdown:
            report_text += f"- {f}: (A={a_mul}, R={r_mul})\n"

        st.download_button("📥 Download Summary Report", data=report_text, file_name="loan_risk_report.txt", mime="text/plain")
else:
    st.info("Fill the form above and click **Calculate Risk** to see the posterior probability.")