import os
import sqlite3
import pandas as pd
import streamlit as st

try:
    from database.database import initialize_database
except Exception as e:
    initialize_database = None
    db_import_error = e
else:
    db_import_error = None

try:
    from modules.vendor_management import (
        fetch_vendors,
        vendor_management_page,
    )
except Exception as e:
    fetch_vendors = None
    vendor_management_page = None
    module_import_error = e
else:
    module_import_error = None


# ==========================================
# APPLICATION CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="Vendor Procurement Assistant",
    page_icon="🏥",
    layout="wide",
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
DATABASE_PATH = os.path.join(DATA_DIR, "procurement.db")

DEFAULT_REQUIREMENTS = {
    "company": "Client XYZ",
    "industry": "Manufacturing",
    "population": 7000,
    "headquarters": "New York",
    "funding": "Self Funded",
    "priorities": [
        "Network Coverage",
        "Low Administrative Fees",
        "Low Network Disruption",
    ],
}

PRIORITY_METRIC_MAP = {
    "Network Coverage": ["network_overlap", "geography", "specialist_access"],
    "Low Administrative Fees": ["monthly_fee", "implementation_fee"],
    "Low Network Disruption": ["disruption"],
    "Plan Design Flexibility": ["individual_deductible", "oop_maximum"],
    "Network Discounts": ["network_discount"],
    "Employee Experience": ["service_score"],
}

HIGHER_IS_BETTER = {
    "network_overlap",
    "geography",
    "specialist_access",
    "network_discount",
    "service_score",
}

LOWER_IS_BETTER = {
    "monthly_fee",
    "implementation_fee",
    "disruption",
    "individual_deductible",
    "family_deductible",
    "oop_maximum",
    "primary_copay",
    "specialist_copay",
}


# ==========================================
# DATABASE CONNECTION & HELPERS
# ==========================================

def get_connection():
    os.makedirs(DATA_DIR, exist_ok=True)
    return sqlite3.connect(DATABASE_PATH)


def ensure_default_database():
    """Ensure data folder and base table exist."""
    os.makedirs(DATA_DIR, exist_ok=True)
    if callable(initialize_database):
        initialize_database()
    else:
        with get_connection() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS vendors (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    vendor_name TEXT NOT NULL,
                    network_overlap REAL,
                    disruption REAL,
                    geography REAL,
                    specialist_access REAL,
                    individual_deductible REAL,
                    family_deductible REAL,
                    oop_maximum REAL,
                    primary_copay REAL,
                    specialist_copay REAL,
                    network_discount REAL,
                    monthly_fee REAL,
                    implementation_fee REAL,
                    service_score REAL
                )
            """)
            conn.commit()


def get_requirements():
    if "requirements" not in st.session_state:
        st.session_state["requirements"] = dict(DEFAULT_REQUIREMENTS)
    return st.session_state["requirements"]


def get_vendors_df():
    """Normalize vendor data into a pandas DataFrame safely."""
    if callable(fetch_vendors):
        data = fetch_vendors()
        if isinstance(data, pd.DataFrame):
            return data
        if isinstance(data, list):
            return pd.DataFrame(data)

    with get_connection() as conn:
        return pd.read_sql_query("SELECT * FROM vendors ORDER BY id ASC", conn)


def compute_weighted_scores(vendors_df, priorities):
    """Score vendors from 0 to 100 based on selected priorities."""
    scored = vendors_df.copy()

    metric_weights = {}
    for col in scored.columns:
        if col in HIGHER_IS_BETTER or col in LOWER_IS_BETTER:
            metric_weights[col] = 1.0

    for priority in priorities:
        for metric in PRIORITY_METRIC_MAP.get(priority, []):
            if metric in metric_weights:
                metric_weights[metric] += 1.5

    if not metric_weights:
        scored["weighted_score"] = 0.0
        return scored

    total_weight = sum(metric_weights.values())
    weighted_sum = pd.Series(0.0, index=scored.index)

    for metric, weight in metric_weights.items():
        series = pd.to_numeric(scored[metric], errors="coerce")
        if series.notna().sum() == 0:
            continue

        filled = series.fillna(series.mean())
        min_val = filled.min()
        max_val = filled.max()

        if max_val == min_val:
            norm = pd.Series(100.0, index=scored.index)
        elif metric in HIGHER_IS_BETTER:
            norm = ((filled - min_val) / (max_val - min_val)) * 100.0
        else:
            norm = ((max_val - filled) / (max_val - min_val)) * 100.0

        weighted_sum += norm * weight

    scored["weighted_score"] = (weighted_sum / total_weight).round(1)
    return scored.sort_values(by="weighted_score", ascending=False)


# ==========================================
# DASHBOARD
# ==========================================

def dashboard():
    reqs = get_requirements()
    vendors_df = get_vendors_df()
    vendor_count = len(vendors_df) if vendors_df is not None else 0

    st.title("Vendor Comparison & Procurement Assistant")
    st.caption(f"COMPANY ABC | {reqs['company'].upper()}")
    st.markdown("---")

    if db_import_error:
        st.warning(f"Note on database module: {db_import_error}")
    if module_import_error:
        st.warning(f"Note on vendor_management module: {module_import_error}")

    st.subheader("Client Overview")
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Employee Population", f"{int(reqs['population']):,}")
    col2.metric("Vendors Registered", vendor_count)
    col3.metric("Funding Arrangement", reqs["funding"])
    col4.metric("Headquarters", reqs["headquarters"])

    st.markdown("---")
    st.subheader("Project Background")
    st.write(f"""
    {reqs['company']} is a {reqs['industry'].lower()} company headquartered in {reqs['headquarters']}.

    The company has approximately {int(reqs['population']):,} medical plan participants
    distributed across multiple geographical locations.

    {reqs['company']} is evaluating medical administration vendors under a
    {reqs['funding'].lower()} arrangement to improve service, network access,
    costs, and employee experience.
    """)

    st.info(
        "Project objective: Evaluate medical vendors against client priorities "
        "and identify the most suitable option."
    )

    st.subheader("Evaluation Areas")
    c1, c2, c3 = st.columns(3)
    c1.markdown("### 🌐 Network")
    c1.write("Network coverage and employee disruption.")
    c2.markdown("### 📋 Plan Design")
    c2.write("Medical benefits and plan design comparison.")
    c3.markdown("### 💰 Costs")
    c3.write("Administrative fees and network discounts.")


# ==========================================
# REQUIREMENT INTAKE
# ==========================================

def requirement_intake():
    reqs = get_requirements()

    st.title("Client Requirement Intake")
    st.write(
        f"Capture {reqs['company']}'s requirements "
        "for the medical vendor selection process."
    )

    with st.form("requirement_form"):
        company = st.text_input("Company Name", value=reqs["company"])
        industry_options = ["Manufacturing", "Technology", "Retail", "Other"]
        industry = st.selectbox(
            "Industry",
            industry_options,
            index=industry_options.index(reqs["industry"]) if reqs["industry"] in industry_options else 0,
        )
        population = st.number_input(
            "Employee Population",
            min_value=1,
            value=int(reqs["population"]),
        )
        headquarters = st.text_input("Headquarters", value=reqs["headquarters"])
        funding_options = ["Self Funded", "Fully Insured"]
        funding = st.selectbox(
            "Funding Arrangement",
            funding_options,
            index=funding_options.index(reqs["funding"]) if reqs["funding"] in funding_options else 0,
        )
        all_priorities = [
            "Network Coverage",
            "Low Administrative Fees",
            "Low Network Disruption",
            "Plan Design Flexibility",
            "Network Discounts",
            "Employee Experience",
        ]
        priorities = st.multiselect(
            "Selection Priorities",
            all_priorities,
            default=[p for p in reqs["priorities"] if p in all_priorities],
        )

        submitted = st.form_submit_button("Save Requirements")
        if submitted:
            st.session_state["requirements"] = {
                "company": company.strip() or "Client XYZ",
                "industry": industry,
                "population": int(population),
                "headquarters": headquarters.strip() or "New York",
                "funding": funding,
                "priorities": priorities,
            }
            st.success("Client requirements saved and applied to scoring!")


# ==========================================
# VENDOR COMPARISON & RECOMMENDATION
# ==========================================

def vendor_comparison():
    reqs = get_requirements()
    st.title("Vendor Comparison Dashboard")

    vendors = get_vendors_df()

    if vendors is None or vendors.empty:
        st.warning("No vendor data available. Add vendors in 'Vendor Management' first.")
        return

    scored_df = compute_weighted_scores(vendors, reqs["priorities"])
    top_vendor = scored_df.iloc[0]

    st.subheader("Recommended Vendor")
    st.success(
        f"**Top Recommendation:** {top_vendor['vendor_name']} "
        f"(Weighted Score: **{top_vendor['weighted_score']} / 100**)"
    )

    if reqs["priorities"]:
        st.caption(f"Scored using priorities: {', '.join(reqs['priorities'])}")

    score_cols = [
        col
        for col in [
            "vendor_name",
            "weighted_score",
            "monthly_fee",
            "implementation_fee",
            "network_overlap",
            "disruption",
            "network_discount",
            "service_score",
        ]
        if col in scored_df.columns
    ]
    st.dataframe(
        scored_df[score_cols],
        use_container_width=True,
        hide_index=True,
    )

    st.subheader("Weighted Score Comparison")
    if "vendor_name" in scored_df.columns and "weighted_score" in scored_df.columns:
        st.bar_chart(scored_df.set_index("vendor_name")["weighted_score"])

    st.subheader("Estimated Annual Admin Fee Comparison")
    if "vendor_name" in scored_df.columns and "monthly_fee" in scored_df.columns:
        pop = int(reqs["population"])
        fee_chart = scored_df[["vendor_name", "monthly_fee"]].copy()
        fee_chart["estimated_annual_admin_cost"] = fee_chart["monthly_fee"] * pop * 12
        st.bar_chart(fee_chart.set_index("vendor_name")["estimated_annual_admin_cost"])

    st.subheader("All Vendor Details")
    st.dataframe(
        scored_df,
        use_container_width=True,
        hide_index=True,
    )


# ==========================================
# ABOUT PROJECT
# ==========================================

def about_project():
    st.title("About This Capstone Project")
    st.write("""
    Vendor Comparison and Procurement Assistant

    Developed as an educational capstone project.

    The application supports:

1. Client requirement intake.
2. Vendor management.
3. Weighted vendor comparison and recommendation.
4. Procurement decision support.
5. Medical administrative cost analysis.
    """)


# ==========================================
# MAIN NAVIGATION
# ==========================================

def main():
    reqs = get_requirements()

    st.sidebar.title("🏥 Procurement Assistant")
    st.sidebar.caption(f"Company ABC | {reqs['company']}")

    page = st.sidebar.radio(
        "Navigation",
        [
            "Dashboard",
            "Requirement Intake",
            "Vendor Management",
            "Vendor Comparison",
            "About Project",
        ],
    )

    if page == "Dashboard":
        dashboard()
    elif page == "Requirement Intake":
        requirement_intake()
    elif page == "Vendor Management":
        if callable(vendor_management_page):
            vendor_management_page()
        else:
            st.warning("Vendor Management page is not available yet.")
    elif page == "Vendor Comparison":
        vendor_comparison()
    elif page == "About Project":
        about_project()


# ==========================================
# APPLICATION ENTRY POINT
# ==========================================

if __name__ == "__main__":
    ensure_default_database()
    main()