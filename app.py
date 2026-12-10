import os
import pandas as pd
import plotly.express as px
import streamlit as st

try:
    from google import genai
except ImportError:
    genai = None

st.set_page_config(
    page_title="UFMS Performance Management System (PMS)",
    page_icon="🏢",
    layout="wide",
)

# ---------------------------------------------------------
# 1. UFMS ROLE CATALOGUE (FROM UFMS PMS DOCUMENT)
# ---------------------------------------------------------
UFMS_ROLE_DEFINITIONS = {
    "Branch Manager": {
        "department": "Branch Operations",
        "reports_to": "Regional / Zonal Leadership",
        "responsibilities": (
            "Oversees overall branch P&L, client relationships, contract renewals, statutory compliance, "
            "staffing levels, and cross-functional coordination across facility and security teams."
        ),
        "expected_outcomes": (
            "Zero major client escalations, target gross margin/budget adherence, full statutory/audit readiness, "
            "and high client & employee retention."
        ),
        "default_kpis": [
            {"kpi_name": "Client Retention Rate", "target": 92.0, "unit": "%"},
            {"kpi_name": "Branch-Wide SLA Adherence", "target": 95.0, "unit": "%"},
            {"kpi_name": "Statutory & Audit Compliance", "target": 100.0, "unit": "%"},
        ],
    },
    "Facility Manager & Field Officers": {
        "department": "Facility Management",
        "reports_to": "Branch Manager",
        "responsibilities": (
            "Manage soft and hard facility services (housekeeping, HVAC/electrical/plumbing upkeep, "
            "vendor coordination, preventive maintenance schedules, work order closure, and site audits)."
        ),
        "expected_outcomes": (
            "Timely ticket/work-order resolution within SLA, completed preventive maintenance checklists, "
            "clean/safe site conditions, and positive site audit scores."
        ),
        "default_kpis": [
            {"kpi_name": "Preventive Maintenance (PM) On-Time Completion", "target": 98.0, "unit": "%"},
            {"kpi_name": "Ticket / Work-Order SLA Resolution", "target": 92.0, "unit": "%"},
            {"kpi_name": "Site Audit Score", "target": 88.0, "unit": "%"},
        ],
    },
    "Security Manager & Field Officers": {
        "department": "Security Services",
        "reports_to": "Branch Manager",
        "responsibilities": (
            "Oversee guard deployment, shift rosters, post orders, access control, patrol checks, "
            "incident reporting, emergency response, and client security compliance."
        ),
        "expected_outcomes": (
            "100% critical post coverage, zero unaddressed security breaches, accurate incident logs within SLA, "
            "and strict adherence to SOPs/post orders."
        ),
        "default_kpis": [
            {"kpi_name": "Critical Post Coverage / Shift Fill Rate", "target": 100.0, "unit": "%"},
            {"kpi_name": "Patrol & Incident Reporting Accuracy", "target": 100.0, "unit": "%"},
            {"kpi_name": "SLA-Compliant Breach Response Rate", "target": 98.0, "unit": "%"},
        ],
    },
    "HR and Admin Manager": {
        "department": "HR & Administration",
        "reports_to": "Branch Manager / Central HR Head",
        "responsibilities": (
            "Leads recruitment/onboarding, statutory payroll and benefits compliance (PF, ESIC, minimum wages, "
            "labour licenses), policy enforcement, employee relations, and office/admin operations."
        ),
        "expected_outcomes": (
            "On-time payroll and statutory filings, target fill rates/turnaround time (TAT) for open roles, "
            "and low avoidable attrition."
        ),
        "default_kpis": [
            {"kpi_name": "Payroll & Statutory Filing Accuracy/Timeliness", "target": 100.0, "unit": "%"},
            {"kpi_name": "Open Role Fill Rate Within TAT (≤15-20 days)", "target": 90.0, "unit": "%"},
            {"kpi_name": "Employee Retention Benchmark", "target": 92.0, "unit": "%"},
        ],
    },
    "HR Executive & Admin Executive": {
        "department": "HR & Administration",
        "reports_to": "HR and Admin Manager",
        "responsibilities": (
            "Execute day-to-day hiring, document verification, attendance/leave processing, "
            "uniform/ID/asset issuance, vendor/office supplies tracking, and grievance logging."
        ),
        "expected_outcomes": (
            "Error-free attendance/onboarding records, timely asset/uniform provisioning, "
            "and prompt resolution of routine staff/admin requests."
        ),
        "default_kpis": [
            {"kpi_name": "Attendance & Onboarding Data Accuracy", "target": 98.0, "unit": "%"},
            {"kpi_name": "Staff Query Resolution Within 24-48h TAT", "target": 95.0, "unit": "%"},
            {"kpi_name": "Pre-Deployment Uniform/ID/Asset Readiness", "target": 100.0, "unit": "%"},
        ],
    },
}

# ---------------------------------------------------------
# 2. INITIALIZE SESSION STATE (UFMS SYNTHETIC DATABASE)
# ---------------------------------------------------------
if "employees" not in st.session_state:
    st.session_state.employees = pd.DataFrame([
        {
            "emp_id": "UFMS-101",
            "name": "Rajeshwar Menon",
            "designation": "Branch Manager",
            "department": "Branch Operations",
            "site": "Hyderabad Hub - Madhapur",
            "manager": "Vikramaditya Rao (Regional Head)",
            "review_status": "Completed",
            "self_appraisal": "Maintained 95% client retention across 14 enterprise accounts and cleared all statutory/labour audits with zero non-conformities.",
            "manager_feedback": "Strong P&L discipline and proactive client escalation management during Q3 renewals. High visibility across client sites.",
            "behaviour_rating": 4.6,
            "client_rating": 4.7,
            "past_scores": [4.2, 4.4, 4.6],
            "pip_status": "Not Required",
            "pip_duration": "N/A",
            "pip_milestones": "N/A",
            "reward_tier": "Outstanding — Gold Recognition + 14% Increment & Performance Bonus",
        },
        {
            "emp_id": "UFMS-102",
            "name": "Suresh Kumar",
            "designation": "Facility Manager & Field Officers",
            "department": "Facility Management",
            "site": "TechPark Site A",
            "manager": "Rajeshwar Menon",
            "review_status": "Completed",
            "self_appraisal": "Completed 99% of HVAC and electrical preventive maintenance checklists on schedule; closed 310 helpdesk work orders.",
            "manager_feedback": "Consistent preventive maintenance execution and clean site audit scores (91%). Vendor cost variance stayed within budget.",
            "behaviour_rating": 4.3,
            "client_rating": 4.4,
            "past_scores": [3.9, 4.1, 4.3],
            "pip_status": "Not Required",
            "pip_duration": "N/A",
            "pip_milestones": "N/A",
            "reward_tier": "Exceeds Expectations — Spot Award + 10% Increment",
        },
        {
            "emp_id": "UFMS-103",
            "name": "Prakash Naik",
            "designation": "Security Manager & Field Officers",
            "department": "Security Services",
            "site": "Industrial Gate 2 (24/7)",
            "manager": "Rajeshwar Menon",
            "review_status": "Submitted",
            "self_appraisal": "Managed night shift guard rosters across 42 posts; experienced last-minute absenteeism spikes on weekends.",
            "manager_feedback": "Two unguarded post delays occurred during shift handovers and incident logs were submitted past SLA. Needs tighter roster backup and SOP discipline.",
            "behaviour_rating": 2.6,
            "client_rating": 2.8,
            "past_scores": [3.4, 3.1, 2.7],
            "pip_status": "Active - 60 Days",
            "pip_duration": "60 Days",
            "pip_milestones": "Week 2: Zero unguarded posts via float-guard pool; Week 4: 100% digital patrol logs within 15-min SLA; Week 8: Client audit sign-off.",
            "reward_tier": "PIP Active — Increment Held Pending Review",
        },
        {
            "emp_id": "UFMS-104",
            "name": "Ananya Krishnan",
            "designation": "HR and Admin Manager",
            "department": "HR & Administration",
            "site": "Hyderabad Hub - Madhapur",
            "manager": "Rajeshwar Menon",
            "review_status": "Completed",
            "self_appraisal": "Processed PF, ESIC, and statutory payroll for 450+ site staff with 100% on-time filing; reduced hiring TAT to 16 days.",
            "manager_feedback": "Zero statutory compliance lapses and strong governance over vendor & labour licenses. Can further improve frontline attrition analytics.",
            "behaviour_rating": 4.4,
            "client_rating": 4.3,
            "past_scores": [4.0, 4.2, 4.4],
            "pip_status": "Not Required",
            "pip_duration": "N/A",
            "pip_milestones": "N/A",
            "reward_tier": "Exceeds Expectations — Leadership Fast-Track + 11% Increment",
        },
        {
            "emp_id": "UFMS-105",
            "name": "Deepak Varma",
            "designation": "HR Executive & Admin Executive",
            "department": "HR & Administration",
            "site": "TechPark Site B",
            "manager": "Ananya Krishnan",
            "review_status": "Pending",
            "self_appraisal": "Handled biometric attendance reconciliation and new joiner ID/uniform kits for 65 deployed guards and housekeepers.",
            "manager_feedback": "Good grooming and punctuality, but attendance regularization entries had 7% manual errors and uniform issuance exceeded 48-hr TAT.",
            "behaviour_rating": 3.2,
            "client_rating": 3.3,
            "past_scores": [3.5, 3.4, 3.2],
            "pip_status": "Watchlist (IDP Assigned)",
            "pip_duration": "30 Days",
            "pip_milestones": "Complete HRMS Excel validation training and achieve >=98% attendance accuracy for 4 consecutive weeks.",
            "reward_tier": "Meets Partial Expectations — Standard 4% Cost-of-Living Adjustment",
        },
    ])

if "kpis" not in st.session_state:
    st.session_state.kpis = pd.DataFrame([
        # UFMS-101 Branch Manager
        {"emp_id": "UFMS-101", "kpi_name": "Client Retention Rate", "target": 92.0, "actual": 95.0, "unit": "%"},
        {"emp_id": "UFMS-101", "kpi_name": "Branch-Wide SLA Adherence", "target": 95.0, "actual": 96.5, "unit": "%"},
        {"emp_id": "UFMS-101", "kpi_name": "Statutory & Audit Compliance", "target": 100.0, "actual": 100.0, "unit": "%"},
        # UFMS-102 Facility Manager & Field Officers
        {"emp_id": "UFMS-102", "kpi_name": "Preventive Maintenance (PM) On-Time Completion", "target": 98.0, "actual": 99.0, "unit": "%"},
        {"emp_id": "UFMS-102", "kpi_name": "Ticket / Work-Order SLA Resolution", "target": 92.0, "actual": 94.0, "unit": "%"},
        {"emp_id": "UFMS-102", "kpi_name": "Site Audit Score", "target": 88.0, "actual": 91.0, "unit": "%"},
        # UFMS-103 Security Manager & Field Officers (Low Performance -> PIP)
        {"emp_id": "UFMS-103", "kpi_name": "Critical Post Coverage / Shift Fill Rate", "target": 100.0, "actual": 82.0, "unit": "%"},
        {"emp_id": "UFMS-103", "kpi_name": "Patrol & Incident Reporting Accuracy", "target": 100.0, "actual": 78.0, "unit": "%"},
        {"emp_id": "UFMS-103", "kpi_name": "SLA-Compliant Breach Response Rate", "target": 98.0, "actual": 80.0, "unit": "%"},
        # UFMS-104 HR and Admin Manager
        {"emp_id": "UFMS-104", "kpi_name": "Payroll & Statutory Filing Accuracy/Timeliness", "target": 100.0, "actual": 100.0, "unit": "%"},
        {"emp_id": "UFMS-104", "kpi_name": "Open Role Fill Rate Within TAT (≤15-20 days)", "target": 90.0, "actual": 93.0, "unit": "%"},
        {"emp_id": "UFMS-104", "kpi_name": "Employee Retention Benchmark", "target": 92.0, "actual": 91.0, "unit": "%"},
        # UFMS-105 HR Executive & Admin Executive (Moderate Gap -> IDP)
        {"emp_id": "UFMS-105", "kpi_name": "Attendance & Onboarding Data Accuracy", "target": 98.0, "actual": 91.0, "unit": "%"},
        {"emp_id": "UFMS-105", "kpi_name": "Staff Query Resolution Within 24-48h TAT", "target": 95.0, "actual": 86.0, "unit": "%"},
        {"emp_id": "UFMS-105", "kpi_name": "Pre-Deployment Uniform/ID/Asset Readiness", "target": 100.0, "actual": 88.0, "unit": "%"},
    ])


# ---------------------------------------------------------
# 3. GEMINI AI HELPER (WITH AUTOMATIC FALLBACKS)
# ---------------------------------------------------------
def call_gemini(prompt: str, fallback_text: str) -> str:
    api_key = st.secrets.get("GEMINI_API_KEY", "") or os.getenv("GEMINI_API_KEY", "")
    if not api_key or genai is None:
        return fallback_text
    try:
        client = genai.Client(api_key=api_key)
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt,
        )
        return response.text or fallback_text
    except Exception:
        return fallback_text


# ---------------------------------------------------------
# 4. INTEGRATED CALCULATION ENGINE (WEIGHTED PMS SCORING)
# Per UFMS PMS Doc Section 4:
# 65% Measurable KPIs & SLA + 20% Supervisor/Behavioural + 15% Client/Stakeholder
# ---------------------------------------------------------
def build_master_scorecard() -> tuple[pd.DataFrame, pd.DataFrame]:
    kpi_df = st.session_state.kpis.copy()
    kpi_df["achievement_%"] = ((kpi_df["actual"] / kpi_df["target"]) * 100).clip(upper=120).round(1)
    kpi_df["kpi_gap_%"] = (100.0 - kpi_df["achievement_%"]).clip(lower=0).round(1)
    kpi_df = kpi_df.merge(
        st.session_state.employees[["emp_id", "name", "designation", "department", "manager"]],
        on="emp_id",
        how="left",
    )

    emp_kpi_agg = (
        kpi_df.groupby("emp_id", as_index=False)
        .agg(
            avg_kpi_pct=("achievement_%", "mean"),
            min_kpi_pct=("achievement_%", "min"),
            gap_count=("achievement_%", lambda s: int((s < 95.0).sum())),
        )
    )
    emp_kpi_agg["avg_kpi_pct"] = emp_kpi_agg["avg_kpi_pct"].round(1)

    master = st.session_state.employees.merge(emp_kpi_agg, on="emp_id", how="left")
    master["avg_kpi_pct"] = master["avg_kpi_pct"].fillna(0.0)
    master["gap_count"] = master["gap_count"].fillna(0).astype(int)

    # Convert KPI % to 5-point scale (100% = 4.5, >=103% = 5.0)
    master["kpi_score_5"] = ((master["avg_kpi_pct"] / 100.0) * 4.5).clip(1.0, 5.0).round(2)

    # Weighted Final Rating: 65% KPI + 20% Manager Behavioural + 15% Client Feedback
    master["final_rating"] = (
        0.65 * master["kpi_score_5"]
        + 0.20 * master["behaviour_rating"]
        + 0.15 * master["client_rating"]
    ).round(2)

    def classify_rating(score: float) -> str:
        if score >= 4.4:
            return "5 - Outstanding"
        elif score >= 3.9:
            return "4 - Exceeds Expectations"
        elif score >= 3.3:
            return "3 - Meets Expectations"
        elif score >= 2.8:
            return "2 - Needs Development (IDP)"
        else:
            return "1 - Unsatisfactory (PIP Required)"

    def recommend_pathway(row) -> str:
        if row["final_rating"] >= 4.4:
            return "High Performance → Rewards & Recognition (Bonus + Fast-Track)"
        elif row["final_rating"] >= 3.9:
            return "High Performance → Spot Award & Merit Increment"
        elif row["final_rating"] >= 3.0:
            return "Development Needs → Individual Development Plan (IDP)"
        else:
            return "Low Performance → Formal PIP (30/60/90-Day)"

    master["rating_band"] = master["final_rating"].apply(classify_rating)
    master["outcome_pathway"] = master["final_rating"].apply(recommend_pathway)
    master["requires_development"] = (master["final_rating"] < 3.9) | (master["gap_count"] > 0)

    return master, kpi_df


master_df, kpi_enriched = build_master_scorecard()

# ---------------------------------------------------------
# 5. SIDEBAR: END-TO-END UFMS WORKFLOW NAVIGATION
# ---------------------------------------------------------
st.sidebar.title("🏢 UFMS PMS Workflow")
st.sidebar.caption("Ultimate Facility Management Services Pvt. Ltd.")

step = st.sidebar.radio(
    "Follow PMS Workflow Stages:",
    [
        "1️⃣ Employee Management (UFMS Roles)",
        "2️⃣ Goals & KPI Calculator",
        "3️⃣ Self & Manager Appraisal",
        "4️⃣ AI Performance Analysis",
        "5️⃣ L&D Plan & PIP Management",
        "6️⃣ Rewards & Recognition",
        "7️⃣ HR Dashboard & Final Review",
    ],
)

st.sidebar.divider()
st.sidebar.markdown(
    "**Workflow Pipeline:**
"
    "1. Employee & Role Setup
"
    "2. KPI Targets → Actuals
"
    "3. Self & Manager Appraisal
"
    "4. AI Performance Analysis
"
    "5. Gaps → L&D | Low → PIP
"
    "6. Rating → Rewards
"
    "7. HR Executive Dashboard"
)

# =========================================================
# STAGE 1: EMPLOYEE MANAGEMENT (UFMS ROLES & HIERARCHY)
# =========================================================
if step == "1️⃣ Employee Management (UFMS Roles)":
    st.title("1️⃣ Employee Management & UFMS Role Master")
    st.caption("Manage employee profiles, reporting lines, and standardized UFMS roles & deliverables.")

    with st.expander("📖 View UFMS Role & Supervision Matrix (Reference)", expanded=False):
        role_rows = []
        for role_name, info in UFMS_ROLE_DEFINITIONS.items():
            role_rows.append({
                "UFMS Role": role_name,
                "Department": info["department"],
                "Reports To": info["reports_to"],
                "Key Responsibilities": info["responsibilities"],
                "Expected Deliverables": info["expected_outcomes"],
            })
        st.dataframe(pd.DataFrame(role_rows), use_container_width=True, hide_index=True)

    tab_dir, tab_add, tab_edit = st.tabs(["👥 Employee Directory", "➕ Add UFMS Employee", "✏️ Edit Employee Profile"])

    with tab_dir:
        dept_sel = st.multiselect(
            "Filter by UFMS Department",
            options=master_df["department"].unique(),
            default=master_df["department"].unique(),
        )
        view_df = master_df[master_df["department"].isin(dept_sel)]
        st.dataframe(
            view_df[[
                "emp_id", "name", "designation", "department", "site",
                "manager", "review_status", "avg_kpi_pct", "final_rating", "rating_band"
            ]],
            use_container_width=True,
            hide_index=True,
        )

    with tab_add:
        with st.form("add_ufms_emp"):
            c1, c2 = st.columns(2)
            new_id = c1.text_input("Employee ID", value=f"UFMS-{101 + len(st.session_state.employees)}")
            new_name = c2.text_input("Employee Name", placeholder="e.g., Kavitha Nair")
            new_role = c1.selectbox("UFMS Designation / Role", list(UFMS_ROLE_DEFINITIONS.keys()))
            role_meta = UFMS_ROLE_DEFINITIONS[new_role]
            new_site = c2.text_input("Assigned Branch / Client Site", value="Hyderabad Hub - Madhapur")
            new_mgr = c1.text_input("Reporting Manager", value=role_meta["reports_to"])
            new_status = c2.selectbox("Appraisal Status", ["Pending", "Submitted", "Completed"])
            auto_seed_kpis = st.checkbox("Auto-assign standard UFMS KPIs for this role", value=True)

            if st.form_submit_button("Save Employee to Database"):
                if not new_name.strip():
                    st.error("Employee Name is required.")
                else:
                    new_emp = pd.DataFrame([{
                        "emp_id": new_id.strip(),
                        "name": new_name.strip(),
                        "designation": new_role,
                        "department": role_meta["department"],
                        "site": new_site.strip(),
                        "manager": new_mgr.strip(),
                        "review_status": new_status,
                        "self_appraisal": "Awaiting self-appraisal submission.",
                        "manager_feedback": "Awaiting manager appraisal evaluation.",
                        "behaviour_rating": 3.5,
                        "client_rating": 3.5,
                        "past_scores": [3.5, 3.6, 3.5],
                        "pip_status": "Not Required",
                        "pip_duration": "N/A",
                        "pip_milestones": "N/A",
                        "reward_tier": "Pending Final Review",
                    }])
                    st.session_state.employees = pd.concat([st.session_state.employees, new_emp], ignore_index=True)

                    if auto_seed_kpis:
                        seeded = pd.DataFrame([
                            {
                                "emp_id": new_id.strip(),
                                "kpi_name": k["kpi_name"],
                                "target": k["target"],
                                "actual": round(k["target"] * 0.95, 1),
                                "unit": k["unit"],
                            }
                            for k in role_meta["default_kpis"]
                        ])
                        st.session_state.kpis = pd.concat([st.session_state.kpis, seeded], ignore_index=True)

                    st.success(f"Added {new_name} ({new_role}) with role-specific KPIs!")
                    st.rerun()

    with tab_edit:
        sel_emp_id = st.selectbox("Select Employee ID", st.session_state.employees["emp_id"].tolist())
        idx = st.session_state.employees[st.session_state.employees["emp_id"] == sel_emp_id].index[0]
        rec = st.session_state.employees.loc[idx]

        with st.form("edit_ufms_emp"):
            u_name = st.text_input("Name", value=rec["name"])
            roles_list = list(UFMS_ROLE_DEFINITIONS.keys())
            default_idx = roles_list.index(rec["designation"]) if rec["designation"] in roles_list else 0
            u_role = st.selectbox("UFMS Role", roles_list, index=default_idx)
            u_site = st.text_input("Branch / Site", value=rec["site"])
            u_mgr = st.text_input("Reporting Manager", value=rec["manager"])
            if st.form_submit_button("Update Profile"):
                st.session_state.employees.loc[idx, ["name", "designation", "department", "site", "manager"]] = [
                    u_name, u_role, UFMS_ROLE_DEFINITIONS[u_role]["department"], u_site, u_mgr
                ]
                st.success("Employee profile updated.")
                st.rerun()

# =========================================================
# STAGE 2: GOALS & KPI CALCULATOR -> FEEDS MANAGER APPRAISAL
# =========================================================
elif step == "2️⃣ Goals & KPI Calculator":
    st.title("2️⃣ Goals & KPI Calculator → Manager Appraisal Feed")
    st.caption("Enter actual operational values against UFMS SLA & compliance targets. Calculated achievement automatically feeds Stage 3 (Manager Appraisal).")

    emp_lookup = dict(zip(master_df["emp_id"], master_df["name"] + " — " + master_df["designation"]))
    selected_emp = st.selectbox("Select Employee", list(emp_lookup.keys()), format_func=lambda x: emp_lookup[x])

    emp_row = master_df[master_df["emp_id"] == selected_emp].iloc[0]
    role_info = UFMS_ROLE_DEFINITIONS.get(emp_row["designation"], {})

    if role_info:
        st.info(f"**Role Expectations ({emp_row['designation']}):** {role_info['expected_outcomes']}")

    col_add, col_calc = st.columns([1, 1.7])

    with col_add:
        st.subheader("Add / Log Role KPI")
        preset_kpis = [k["kpi_name"] for k in role_info.get("default_kpis", [])] + ["Custom KPI..."]
        chosen_preset = st.selectbox("Role-Aligned KPI", preset_kpis)
        kpi_name_val = st.text_input("Custom KPI Name") if chosen_preset == "Custom KPI..." else chosen_preset

        default_t = next((k["target"] for k in role_info.get("default_kpis", []) if k["kpi_name"] == chosen_preset), 95.0)
        t_val = st.number_input("Target Standard", min_value=1.0, value=float(default_t), step=1.0)
        a_val = st.number_input("Actual Achieved", min_value=0.0, value=float(default_t * 0.96), step=1.0)
        u_val = st.text_input("Unit", value="%")

        calc_pct = min((a_val / t_val) * 100, 120.0)
        st.metric("Computed KPI Achievement", f"{calc_pct:.1f}%", delta=f"{calc_pct - 100:.1f}% vs Target")

        if st.button("Save KPI & Sync to Appraisal"):
            if kpi_name_val.strip():
                new_k = pd.DataFrame([{
                    "emp_id": selected_emp,
                    "kpi_name": kpi_name_val.strip(),
                    "target": float(t_val),
                    "actual": float(a_val),
                    "unit": u_val.strip() or "%",
                }])
                st.session_state.kpis = pd.concat([st.session_state.kpis, new_k], ignore_index=True)
                st.success("KPI logged and synced to Manager Appraisal!")
                st.rerun()

    with col_calc:
        st.subheader(f"KPI Scorecard for {emp_row['name']} (Edit Actuals Live)")
        emp_kpis_raw = st.session_state.kpis[st.session_state.kpis["emp_id"] == selected_emp].copy()
        edited_emp_kpis = st.data_editor(emp_kpis_raw, num_rows="dynamic", use_container_width=True, key="kpi_editor")

        if st.button("Recalculate & Push to Manager Appraisal"):
            others = st.session_state.kpis[st.session_state.kpis["emp_id"] != selected_emp]
            st.session_state.kpis = pd.concat([others, edited_emp_kpis], ignore_index=True)
            st.success("KPI achievement updated! Ready for Stage 3: Self & Manager Appraisal.")
            st.rerun()

        emp_kpis_display = kpi_enriched[kpi_enriched["emp_id"] == selected_emp]
        st.dataframe(
            emp_kpis_display[["kpi_name", "target", "actual", "unit", "achievement_%", "kpi_gap_%"]],
            use_container_width=True,
            hide_index=True,
        )
        st.success(
            f"**Auto-Computed KPI Score for Appraisal (65% Weightage):** "
            f"`{emp_row['avg_kpi_pct']}%` → **`{emp_row['kpi_score_5']} / 5.0`**"
        )

# =========================================================
# STAGE 3: SELF-APPRAISAL & MANAGER APPRAISAL
# =========================================================
elif step == "3️⃣ Self & Manager Appraisal":
    st.title("3️⃣ Self-Appraisal & Manager Appraisal")
    st.caption("Combines auto-calculated KPI scores (65%) with Manager Behavioural Evaluation (20%) and Client Feedback (15%).")

    emp_lookup = dict(zip(master_df["emp_id"], master_df["name"] + " — " + master_df["designation"]))
    sel_id = st.selectbox("Select Employee for Appraisal", list(emp_lookup.keys()), format_func=lambda x: emp_lookup[x])

    idx = st.session_state.employees[st.session_state.employees["emp_id"] == sel_id].index[0]
    row_m = master_df[master_df["emp_id"] == sel_id].iloc[0]

    # Top Summary from Step 2
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("KPI Score (65% Wt)", f"{row_m['kpi_score_5']} / 5.0", f"{row_m['avg_kpi_pct']}% Avg KPI")
    c2.metric("Behavioural Score (20% Wt)", f"{row_m['behaviour_rating']} / 5.0")
    c3.metric("Client Feedback (15% Wt)", f"{row_m['client_rating']} / 5.0")
    c4.metric("Weighted Final Rating", f"{row_m['final_rating']} / 5.0", row_m["rating_band"])

    st.divider()

    col_self, col_mgr = st.columns(2)
    with col_self:
        st.subheader("📝 Employee Self-Appraisal")
        self_text = st.text_area(
            "Key Deliverables, Site Achievements & Challenges",
            value=row_m["self_appraisal"],
            height=150,
        )
        st.markdown("**Operational & Behavioural Standards (UFMS Policy):**")
        st.caption("• Punctuality, uniform/grooming discipline & high site visibility
• Zero tolerance for compliance lapses or falsified logs
• Escalation discipline & client de-escalation")

    with col_mgr:
        st.subheader(f"👔 Manager Evaluation ({row_m['manager']})")
        mgr_text = st.text_area(
            "Manager Behavioural Observations & Evidence",
            value=row_m["manager_feedback"],
            height=150,
        )
        b_score = st.slider("Supervisor / Behavioural Rating (1.0 – 5.0)", 1.0, 5.0, float(row_m["behaviour_rating"]), 0.1)
        c_score = st.slider("Client / Stakeholder CSAT Rating (1.0 – 5.0)", 1.0, 5.0, float(row_m["client_rating"]), 0.1)
        r_status = st.selectbox(
            "Appraisal Workflow Status",
            ["Pending", "Submitted", "Completed"],
            index=["Pending", "Submitted", "Completed"].index(row_m["review_status"]),
        )

    if st.button("Submit Appraisal & Trigger AI Analysis"):
        st.session_state.employees.loc[idx, ["self_appraisal", "manager_feedback", "behaviour_rating", "client_rating", "review_status"]] = [
            self_text, mgr_text, b_score, c_score, r_status
        ]
        st.success("Appraisal saved! Proceed to Stage 4 (AI Performance Analysis).")
        st.rerun()

# =========================================================
# STAGE 4: APPRAISAL -> AI PERFORMANCE ANALYSIS
# =========================================================
elif step == "4️⃣ AI Performance Analysis":
    st.title("4️⃣ AI Performance Analysis (Strengths, Gaps & Feedback Audit)")
    st.caption("Synthesizes KPI data, self-appraisal, and manager feedback to identify strengths, gaps, and next steps.")

    emp_lookup = dict(zip(master_df["emp_id"], master_df["name"] + " — " + master_df["designation"]))
    sel_id = st.selectbox("Select Employee to Analyze", list(emp_lookup.keys()), format_func=lambda x: emp_lookup[x])
    emp_m = master_df[master_df["emp_id"] == sel_id].iloc[0]
    emp_k = kpi_enriched[kpi_enriched["emp_id"] == sel_id]

    c1, c2, c3 = st.columns(3)
    c1.metric("Final Weighted Rating", f"{emp_m['final_rating']} / 5.0", emp_m["rating_band"])
    c2.metric("KPIs Below 95% Target", int(emp_m["gap_count"]))
    c3.metric("Recommended Pathway", "Rewards" if emp_m["final_rating"] >= 3.9 else ("PIP" if emp_m["final_rating"] < 3.0 else "IDP / L&D"))

    st.dataframe(emp_k[["kpi_name", "target", "actual", "achievement_%", "kpi_gap_%"]], use_container_width=True, hide_index=True)

    if st.button("Run AI Performance & Feedback Analysis"):
        gaps_df = emp_k[emp_k["achievement_%"] < 95.0]
        gap_list = gaps_df["kpi_name"].tolist()
        kpi_records = emp_k[["kpi_name", "target", "actual", "achievement_%"]].to_dict(orient="records")

        prompt = (
            f"Perform an HR appraisal analysis for {emp_m['name']}, {emp_m['designation']} ({emp_m['department']}) at Ultimate Facility Management Services. "
            f"Final rating: {emp_m['final_rating']}/5 ({emp_m['rating_band']}). KPIs: {kpi_records}. "
            f"Self-appraisal: '{emp_m['self_appraisal']}'. Manager feedback: '{emp_m['manager_feedback']}'. "
            "Provide: (1) Executive Summary, (2) Key Strengths, (3) Performance & Behavioural Gaps, (4) Manager Feedback Quality Check, and (5) Routing Decision (Rewards vs L&D vs PIP)."
        )

        strengths_kpis = emp_k[emp_k["achievement_%"] >= 95.0]["kpi_name"].tolist()
        fallback = f"""
### 🧠 AI Performance Synthesis: {emp_m['name']} ({emp_m['designation']})

* **1. Overall Performance Outlook:** Weighted score of **{emp_m['final_rating']} / 5.0** (**{emp_m['rating_band']}**) across KPIs ({emp_m['avg_kpi_pct']}%), Supervisor Behaviour ({emp_m['behaviour_rating']}/5), and Client Feedback ({emp_m['client_rating']}/5).
* **2. Key Strengths:** Strong delivery on {', '.join(strengths_kpis) if strengths_kpis else 'core site attendance and grooming standards'}.
* **3. Identified Performance Gaps:** {', '.join(gap_list) if gap_list else 'No critical KPI shortfalls (<95%); ready for stretch leadership assignments.'}
* **4. Manager Feedback Audit:** Supervisor notes reference concrete operational evidence (*"{emp_m['manager_feedback'][:110]}..."*). Ensure bi-weekly site logs remain attached to substantiate ratings.
* **5. Automated Workflow Routing:** **{emp_m['outcome_pathway']}**
"""
        st.markdown(call_gemini(prompt, fallback))

# =========================================================
# STAGE 5: PERFORMANCE GAPS -> AI L&D PLAN | LOW PERF -> PIP
# =========================================================
elif step == "5️⃣ L&D Plan & PIP Management":
    st.title("5️⃣ Performance Gaps → AI L&D Plan | Low Performance → PIP")
    st.caption("Route competency gaps to targeted AI Learning & Development plans, and manage 30/60/90-day PIPs for low performers.")

    tab_ld, tab_pip = st.tabs(["🎓 AI Learning & Development (IDP)", "⚠️ Performance Improvement Plan (PIP)"])

    # TAB 1: AI L&D PLAN FOR PERFORMANCE GAPS
    with tab_ld:
        st.subheader("AI Learning & Development (L&D) Plan Generator")
        emp_lookup = dict(zip(master_df["emp_id"], master_df["name"] + " — " + master_df["designation"]))
        sel_ld_id = st.selectbox("Select Employee for L&D Plan", list(emp_lookup.keys()), format_func=lambda x: emp_lookup[x], key="ld_sel")
        emp_ld = master_df[master_df["emp_id"] == sel_ld_id].iloc[0]
        gaps_ld = kpi_enriched[(kpi_enriched["emp_id"] == sel_ld_id) & (kpi_enriched["achievement_%"] < 98.0)]

        st.write("**Detected KPI & Competency Gaps:**")
        if len(gaps_ld) > 0:
            st.dataframe(gaps_ld[["kpi_name", "target", "actual", "achievement_%", "kpi_gap_%"]], use_container_width=True, hide_index=True)
        else:
            st.success("All KPIs are ≥ 98%! Generate an advanced leadership & multi-site management L&D plan.")

        if st.button("Generate AI L&D Plan"):
            gap_names = gaps_ld["kpi_name"].tolist() or ["Multi-Site P&L & Client Expansion"]
            prompt = (
                f"Create a structured 30-day Individual Development & L&D Plan for {emp_ld['name']} ({emp_ld['designation']}) "
                f"at a facility & security management firm to close these KPI gaps: {gap_names}. "
                "Include training modules, on-the-job coaching, and target KPI improvement."
            )
            fallback = f"""
### 🎓 Tailored L&D / IDP Roadmap for {emp_ld['name']} ({emp_ld['designation']})

| Competency Gap | Recommended Training / Intervention | Delivery Format | Expected KPI Lift |
| :--- | :--- | :--- | :--- |
| **{gap_names[0]}** | Root-Cause SLA & Roster Optimization Lab | Practical Workshop + Shadowing | +10–15% SLA / Accuracy |
| **Operational Documentation** | Digital Audit, Patrol & HRMS Data Hygiene | Hands-on SOP Simulation | ≥ 98% Log Accuracy |
| **Client De-escalation** | High-Stakes Client & Site Stakeholder Handling | Roleplay with Branch Manager | ≥ 4.5 / 5.0 Client CSAT |
"""
            st.markdown(call_gemini(prompt, fallback))

    # TAB 2: FORMAL PIP MANAGEMENT FOR LOW PERFORMANCE
    with tab_pip:
        st.subheader("⚠️ Formal Performance Improvement Plan (PIP) Tracker (30 / 60 / 90 Days)")
        st.caption("Employees with Final Rating < 3.0 or repeated SLA/compliance breaches are placed on structured PIPs.")

        pip_candidates = master_df[(master_df["final_rating"] < 3.3) | (master_df["pip_status"] != "Not Required")]
        st.dataframe(
            pip_candidates[["emp_id", "name", "designation", "site", "final_rating", "pip_status", "pip_duration", "pip_milestones"]],
            use_container_width=True,
            hide_index=True,
        )

        st.divider()
        st.subheader("Assign / Update Employee PIP")
        pip_emp_id = st.selectbox("Select Employee to Manage PIP", master_df["emp_id"].tolist(), key="pip_emp")
        p_idx = st.session_state.employees[st.session_state.employees["emp_id"] == pip_emp_id].index[0]
        p_row = st.session_state.employees.loc[p_idx]

        with st.form("pip_form"):
            c1, c2 = st.columns(2)
            new_pip_status = c1.selectbox(
                "PIP Status",
                ["Not Required", "Watchlist (IDP Assigned)", "Active - 30 Days", "Active - 60 Days", "Active - 90 Days", "Completed - Cleared", "Escalated - HR Action"],
                index=0 if p_row["pip_status"] not in ["Not Required", "Watchlist (IDP Assigned)", "Active - 30 Days", "Active - 60 Days", "Active - 90 Days", "Completed - Cleared", "Escalated - HR Action"] else ["Not Required", "Watchlist (IDP Assigned)", "Active - 30 Days", "Active - 60 Days", "Active - 90 Days", "Completed - Cleared", "Escalated - HR Action"].index(p_row["pip_status"]),
            )
            new_pip_dur = c2.selectbox("PIP Duration", ["N/A", "30 Days", "60 Days", "90 Days"])
            new_milestones = st.text_area(
                "Weekly Check-in Milestones & Target Standards",
                value=p_row["pip_milestones"] if p_row["pip_milestones"] != "N/A" else "Week 2: Zero unguarded posts/SLA breaches; Week 4: 100% audit compliance.",
            )
            if st.form_submit_button("Save PIP Plan"):
                st.session_state.employees.loc[p_idx, ["pip_status", "pip_duration", "pip_milestones"]] = [
                    new_pip_status, new_pip_dur, new_milestones
                ]
                st.success(f"Updated PIP record for {p_row['name']}.")
                st.rerun()

# =========================================================
# STAGE 6: FINAL PERFORMANCE RATING -> REWARDS & RECOGNITION
# =========================================================
elif step == "6️⃣ Rewards & Recognition":
    st.title("6️⃣ Final Performance Rating → Rewards & Recognition")
    st.caption("Links final weighted ratings to UFMS recognition awards, performance bonuses, role progression, and annual increments.")

    st.dataframe(
        master_df[[
            "emp_id", "name", "designation", "department", "avg_kpi_pct",
            "final_rating", "rating_band", "pip_status", "reward_tier"
        ]],
        use_container_width=True,
        hide_index=True,
    )

    st.divider()
    st.subheader("Approve / Customize Reward & Increment Decision")
    rew_emp_id = st.selectbox("Select Employee", master_df["emp_id"].tolist(), key="rew_sel")
    r_idx = st.session_state.employees[st.session_state.employees["emp_id"] == rew_emp_id].index[0]
    r_row = master_df[master_df["emp_id"] == rew_emp_id].iloc[0]

    st.info(f"**System Recommendation ({r_row['rating_band']} — {r_row['final_rating']}/5.0):** {r_row['outcome_pathway']}")

    with st.form("reward_form"):
        reward_options = [
            "Outstanding — Gold Recognition + 14% Increment & Performance Bonus",
            "Exceeds Expectations — Leadership Fast-Track + 11% Increment",
            "Exceeds Expectations — Spot Award + 10% Increment",
            "Meets Expectations — 7% Merit Increment",
            "Meets Partial Expectations — Standard 4% Cost-of-Living Adjustment",
            "PIP Active — Increment Held Pending Review",
        ]
        chosen_reward = st.text_input("Approved Reward & Increment Package", value=r_row["reward_tier"])
        if st.form_submit_button("Confirm Reward & Increment Allocation"):
            st.session_state.employees.loc[r_idx, "reward_tier"] = chosen_reward
            st.success(f"Saved reward decision for {r_row['name']}.")
            st.rerun()

# =========================================================
# STAGE 7: HR DASHBOARD & FINAL REVIEW
# =========================================================
elif step == "7️⃣ HR Dashboard & Final Review":
    st.title("7️⃣ HR Executive Dashboard & Final Review")
    st.caption("Organization-wide roll-up across UFMS departments, rating distributions, appraisals, L&D, PIPs, and rewards.")

    # Top KPI Strip
    total_emp = len(master_df)
    completed_cnt = int((master_df["review_status"] == "Completed").sum())
    pending_cnt = int((master_df["review_status"] != "Completed").sum())
    dev_needed_cnt = int(master_df["requires_development"].sum())
    active_pip_cnt = int(master_df["pip_status"].str.startswith("Active").sum())
    reward_eligible_cnt = int((master_df["final_rating"] >= 3.9).sum())

    k1, k2, k3, k4, k5, k6 = st.columns(6)
    k1.metric("Total Employees", total_emp)
    k2.metric("Completed Appraisals", f"{completed_cnt}/{total_emp}")
    k3.metric("Pending / Submitted", pending_cnt)
    k4.metric("Requiring Development", dev_needed_cnt)
    k5.metric("Active PIPs", active_pip_cnt)
    k6.metric("Reward / Bonus Eligible", reward_eligible_cnt)

    st.divider()

    # Row 1: Department-wise Average Performance & Employee Rating Distribution
    col1, col2 = st.columns(2)

    with col1:
        st.subheader("1. Department-Wise Average Performance")
        dept_perf = (
            master_df.groupby("department", as_index=False)
            .agg(
                Avg_Rating=("final_rating", "mean"),
                Avg_KPI_Pct=("avg_kpi_pct", "mean"),
            )
            .round(2)
        )
        fig_dept = px.bar(
            dept_perf,
            x="department",
            y="Avg_Rating",
            color="department",
            text="Avg_Rating",
            range_y=[0, 5.2],
            labels={"department": "Department", "Avg_Rating": "Avg Rating (out of 5.0)"},
            color_discrete_sequence=px.colors.qualitative.Bold,
        )
        fig_dept.update_traces(textposition="outside")
        st.plotly_chart(fig_dept, use_container_width=True)

    with col2:
        st.subheader("2. Employee Rating Distribution")
        rating_dist = master_df["rating_band"].value_counts().reset_index()
        rating_dist.columns = ["Rating Band", "Employees"]
        fig_rating = px.pie(
            rating_dist,
            names="Rating Band",
            values="Employees",
            hole=0.4,
            color_discrete_sequence=px.colors.qualitative.Set2,
        )
        st.plotly_chart(fig_rating, use_container_width=True)

    # Row 2: Pending vs Completed Appraisals & PIP Status Breakdown
    col3, col4 = st.columns(2)

    with col3:
        st.subheader("3. Pending & Completed Appraisals")
        app_status = master_df["review_status"].value_counts().reset_index()
        app_status.columns = ["Appraisal Status", "Count"]
        fig_app = px.pie(
            app_status,
            names="Appraisal Status",
            values="Count",
            color="Appraisal Status",
            color_discrete_map={
                "Completed": "#27ae60",
                "Submitted": "#f39c12",
                "Pending": "#95a5a6",
            },
        )
        st.plotly_chart(fig_app, use_container_width=True)

    with col4:
        st.subheader("4. PIP & Development Status Overview")
        pip_dist = master_df["pip_status"].value_counts().reset_index()
        pip_dist.columns = ["PIP / IDP Status", "Employees"]
        fig_pip = px.bar(
            pip_dist,
            x="PIP / IDP Status",
            y="Employees",
            color="PIP / IDP Status",
            text="Employees",
            color_discrete_sequence=px.colors.qualitative.Safe,
        )
        fig_pip.update_traces(textposition="outside")
        st.plotly_chart(fig_pip, use_container_width=True)

    st.divider()

    # Row 3: Actionable Lists (Employees Requiring Development, PIP Status, Rewards & Increments)
    tab_dev, tab_pip_list, tab_rew_list = st.tabs([
        "📚 Employees Requiring Development",
        "⚠️ PIP Status Tracker",
        "🏆 Rewards & Increment Recommendations",
    ])

    with tab_dev:
        dev_df = master_df[master_df["requires_development"]]
        st.dataframe(
            dev_df[["emp_id", "name", "designation", "department", "avg_kpi_pct", "gap_count", "final_rating", "outcome_pathway"]],
            use_container_width=True,
            hide_index=True,
        )

    with tab_pip_list:
        st.dataframe(
            master_df[["emp_id", "name", "designation", "site", "final_rating", "pip_status", "pip_duration", "pip_milestones"]],
            use_container_width=True,
            hide_index=True,
        )

    with tab_rew_list:
        st.dataframe(
            master_df[["emp_id", "name", "designation", "department", "final_rating", "rating_band", "reward_tier"]],
            use_container_width=True,
            hide_index=True,
        )
