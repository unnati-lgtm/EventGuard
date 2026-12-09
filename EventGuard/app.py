import streamlit as st
import pandas as pd
import plotly.express as px

from pathlib import Path

from filter_engine import run_filter
from db import (
    init_db,
    load_dashboard_data,
    get_database_stats
)


# ================= PAGE CONFIG =================

st.set_page_config(
    page_title="EventGuard | Data Protection",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded"
)


# ================= DATABASE =================

init_db()

FILE_PATH = Path(__file__).parent / "event_registrations_500_v2.xlsx"


# ================= CUSTOM CSS =================

st.markdown("""
<style>

.stApp {
    background: linear-gradient(135deg, #0b1120 0%, #10172a 100%);
    color: #f1f5f9;
}

[data-testid="stSidebar"] {
    background: #0a1020;
    border-right: 1px solid #25304a;
}

.block-container {
    padding-top: 2rem;
    padding-bottom: 3rem;
}

h1, h2, h3 {
    color: #f8fafc !important;
}

p, label {
    color: #cbd5e1;
}

[data-testid="stMetric"] {
    background: linear-gradient(145deg, #17233b, #111a2e);
    border: 1px solid #293a5c;
    padding: 22px;
    border-radius: 16px;
    box-shadow: 0 8px 24px rgba(0,0,0,0.18);
}

[data-testid="stMetricLabel"] {
    color: #94a3b8 !important;
}

[data-testid="stMetricValue"] {
    color: #60a5fa !important;
}

.stButton > button {
    background: linear-gradient(90deg, #2563eb, #7c3aed);
    color: white;
    border: none;
    border-radius: 10px;
    padding: 0.65rem 1.2rem;
    font-weight: 600;
    transition: 0.2s;
}

.stButton > button:hover {
    background: linear-gradient(90deg, #3b82f6, #8b5cf6);
    border: none;
    transform: translateY(-2px);
}

[data-testid="stDataFrame"] {
    border: 1px solid #293a5c;
    border-radius: 12px;
}

[data-testid="stFileUploader"] {
    background: #111a2e;
    border: 1px dashed #3b82f6;
    border-radius: 15px;
    padding: 15px;
}

hr {
    border-color: #293a5c;
}

</style>
""", unsafe_allow_html=True)


# ================= SIDEBAR =================

with st.sidebar:

    st.markdown("""
    <div style="padding:10px 0 25px 0">
        <h1 style="color:#60a5fa !important;">🛡️ EventGuard</h1>
        <p style="color:#64748b;">SMART DATA PROTECTION</p>
    </div>
    """, unsafe_allow_html=True)

    page = st.radio(
        "NAVIGATION",
        [
            "Dashboard",
            "Upload & Validate",
            "Clean Records",
            "Quarantine Records",
            "Analytics"
        ]
    )

    st.divider()

    st.markdown("### ⚙️ System Settings")

    bloom_size = st.number_input(
        "Bloom Filter Size",
        min_value=100,
        max_value=1000000,
        value=10000,
        step=1000
    )

    st.info("SQLite database stores processed records persistently.")

    st.caption("EventGuard v2.0")


# ================= LOAD DATABASE =================

clean_df, quarantine_df = load_dashboard_data()

stats = get_database_stats()

total_clean = stats["total_clean"]
total_quarantine = stats["total_quarantine"]
total_duplicates = stats["total_duplicates"]

total_records = total_clean + total_quarantine

rejection_rate = (
    (total_quarantine / total_records) * 100
    if total_records > 0
    else 0
)


# ================= HEADER =================

st.markdown("""
<div style="
    background:linear-gradient(100deg,#172554,#312e81);
    padding:28px;
    border-radius:18px;
    border:1px solid #3730a3;
    margin-bottom:25px;
">
    <h1 style="margin:0;color:white !important;">
        🛡️ EventGuard Control Center
    </h1>
    <p style="margin-top:10px;color:#bfdbfe;">
        Smart Event Registration Validation & Data Quality Monitoring
    </p>
</div>
""", unsafe_allow_html=True)


# ================= DASHBOARD =================

if page == "Dashboard":

    st.subheader("📊 System Overview")

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Total Processed",
        f"{total_records:,}"
    )

    col2.metric(
        "Verified Records",
        f"{total_clean:,}"
    )

    col3.metric(
        "Quarantined",
        f"{total_quarantine:,}"
    )

    col4.metric(
        "Rejection Rate",
        f"{rejection_rate:.1f}%"
    )

    st.divider()

    left, right = st.columns([1.5, 1])

    with left:

        st.subheader("📈 Registration Quality")

        quality_df = pd.DataFrame({
            "Category": ["Clean", "Quarantine"],
            "Count": [total_clean, total_quarantine]
        })

        fig = px.pie(
            quality_df,
            names="Category",
            values="Count",
            hole=0.65,
            color="Category",
            color_discrete_map={
                "Clean": "#3b82f6",
                "Quarantine": "#f43f5e"
            }
        )

        fig.update_layout(
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font_color="#e2e8f0",
            legend_title=""
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

    with right:

        st.subheader("🗄️ Database Status")

        st.metric(
            "Stored Clean Registrations",
            total_clean
        )

        st.metric(
            "Stored Quarantine Records",
            total_quarantine
        )

        st.metric(
            "Stored Duplicates",
            total_duplicates
        )

        st.success("SQLite database connected")


    st.divider()

    st.subheader("🕒 Latest Batch")

    if "last_summary" in st.session_state:

        summary = st.session_state["last_summary"]

        c1, c2, c3, c4 = st.columns(4)

        c1.metric("Input", summary["total_input"])

        c2.metric("Clean", summary["clean_count"])

        c3.metric(
            "Duplicates",
            summary["duplicates_blocked"]
        )

        c4.metric(
            "Bad Data",
            summary["bad_data_quarantined"]
        )

    else:

        st.info(
            "No new batch processed in this session. "
            "Upload a dataset to begin validation."
        )


# ================= UPLOAD & VALIDATE =================

elif page == "Upload & Validate":

    st.subheader("📂 Registration Data Center")

    st.write(
        "Upload your Excel or CSV registration dataset "
        "and validate it using EventGuard."
    )

    uploaded_file = st.file_uploader(
        "Upload Registration Dataset",
        type=["xlsx", "xls", "csv"]
    )

    input_df = None

    if uploaded_file:

        try:

            if uploaded_file.name.endswith(".csv"):

                input_df = pd.read_csv(uploaded_file)

            else:

                input_df = pd.read_excel(uploaded_file)

        except Exception as e:

            st.error(f"Unable to read file: {e}")

    else:

        if FILE_PATH.exists():

            input_df = pd.read_excel(FILE_PATH)

            st.info(
                f"Default dataset available: {FILE_PATH.name}"
            )

        else:

            st.warning(
                "Upload a file to start validation."
            )


    if input_df is not None:

        st.success(
            f"Dataset loaded successfully — {len(input_df)} records"
        )

        st.subheader("📋 Dataset Preview")

        st.dataframe(
            input_df.head(20),
            use_container_width=True,
            hide_index=True
        )

        required_columns = [
            "reg_id",
            "attendee_name",
            "email",
            "ticket_type",
            "amount",
            "submitted_at"
        ]

        missing_columns = [
            col for col in required_columns
            if col not in input_df.columns
        ]

        if missing_columns:

            st.error(
                f"Missing required columns: {missing_columns}"
            )

        else:

            st.divider()

            if st.button(
                "🚀 Start EventGuard Validation",
                use_container_width=True
            ):

                with st.spinner(
                    "Running Bloom Filter and validation engine..."
                ):

                    try:

                        result = run_filter(
                            input_df,
                            bloom_size=int(bloom_size),
                            persist_to_db=True
                        )

                        st.session_state["last_summary"] = (
                            result["summary"]
                        )

                        st.session_state["last_clean"] = (
                            result["clean_df"]
                        )

                        st.session_state["last_quarantine"] = (
                            result["quarantine_df"]
                        )

                        st.success(
                            "Validation completed successfully!"
                        )

                        st.balloons()

                    except Exception as e:

                        st.error(
                            f"Validation failed: {e}"
                        )


    if "last_summary" in st.session_state:

        st.divider()

        st.subheader("🎯 Validation Results")

        summary = st.session_state["last_summary"]

        c1, c2, c3, c4 = st.columns(4)

        c1.metric("Total Input", summary["total_input"])

        c2.metric("Clean Records", summary["clean_count"])

        c3.metric(
            "Duplicates Blocked",
            summary["duplicates_blocked"]
        )

        c4.metric(
            "Bad Data",
            summary["bad_data_quarantined"]
        )


# ================= CLEAN RECORDS =================

elif page == "Clean Records":

    st.subheader("✅ Verified Registration Records")

    st.write(
        "These registrations are stored in the clean database."
    )

    if not clean_df.empty:

        search = st.text_input(
            "🔍 Search clean records"
        )

        filtered_df = clean_df.copy()

        if search:

            mask = filtered_df.astype(str).apply(
                lambda col: col.str.contains(
                    search,
                    case=False,
                    na=False
                )
            ).any(axis=1)

            filtered_df = filtered_df[mask]

        st.metric(
            "Total Verified Records",
            len(filtered_df)
        )

        st.dataframe(
            filtered_df,
            use_container_width=True,
            hide_index=True
        )

        st.download_button(
            "⬇️ Download Clean CSV",
            filtered_df.to_csv(index=False).encode("utf-8"),
            "eventguard_clean.csv",
            "text/csv"
        )

        st.download_button(
            "⬇️ Download Clean Excel",
            filtered_df.to_csv(index=False).encode("utf-8"),
            "eventguard_clean.csv",
            "text/csv"
        )

    else:

        st.info("No clean registrations found.")


# ================= QUARANTINE RECORDS =================

elif page == "Quarantine Records":

    st.subheader("⚠️ Quarantine Monitoring Center")

    st.write(
        "Rejected or suspicious registrations are stored here."
    )

    if not quarantine_df.empty:

        st.metric(
            "Total Quarantine Records",
            len(quarantine_df)
        )

        if "reject_reason" in quarantine_df.columns:

            reasons = quarantine_df["reject_reason"].dropna().unique()

            selected_reason = st.selectbox(
                "Filter by rejection reason",
                ["All"] + list(reasons)
            )

            filtered_df = quarantine_df.copy()

            if selected_reason != "All":

                filtered_df = filtered_df[
                    filtered_df["reject_reason"] == selected_reason
                ]

        else:

            filtered_df = quarantine_df.copy()

        st.dataframe(
            filtered_df,
            use_container_width=True,
            hide_index=True
        )

        st.download_button(
            "⬇️ Download Quarantine CSV",
            filtered_df.to_csv(index=False).encode("utf-8"),
            "eventguard_quarantine.csv",
            "text/csv"
        )

    else:

        st.success("No quarantined records found.")


# ================= ANALYTICS =================

elif page == "Analytics":

    st.subheader("📈 Data Quality Analytics")

    if not quarantine_df.empty:

        if "reject_reason" in quarantine_df.columns:

            reason_counts = (
                quarantine_df["reject_reason"]
                .value_counts()
                .reset_index()
            )

            reason_counts.columns = [
                "Reject Reason",
                "Count"
            ]

            st.subheader("🚨 Rejection Reasons")

            fig = px.bar(
                reason_counts,
                x="Reject Reason",
                y="Count",
                color="Count",
                color_continuous_scale="Reds"
            )

            fig.update_layout(
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                font_color="#e2e8f0"
            )

            st.plotly_chart(
                fig,
                use_container_width=True
            )

            st.dataframe(
                reason_counts,
                use_container_width=True,
                hide_index=True
            )

    else:

        st.info("No rejection data available for analytics.")


    st.divider()

    st.subheader("💰 Verified Revenue Analytics")

    if not clean_df.empty and "amount" in clean_df.columns:

        total_revenue = pd.to_numeric(
            clean_df["amount"],
            errors="coerce"
        ).fillna(0).sum()

        st.metric(
            "Verified Registration Revenue",
            f"₹{total_revenue:,.2f}"
        )

        if "ticket_type" in clean_df.columns:

            revenue_by_ticket = (
                clean_df.assign(
                    amount=pd.to_numeric(
                        clean_df["amount"],
                        errors="coerce"
                    ).fillna(0)
                )
                .groupby("ticket_type")["amount"]
                .sum()
                .reset_index()
            )

            fig = px.bar(
                revenue_by_ticket,
                x="ticket_type",
                y="amount",
                color="ticket_type",
                title="Revenue by Ticket Type"
            )

            fig.update_layout(
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                font_color="#e2e8f0"
            )

            st.plotly_chart(
                fig,
                use_container_width=True
            )

    else:

        st.info("No verified revenue data available.")


# ================= FOOTER =================

st.divider()

st.markdown("""
<div style="text-align:center;color:#64748b;padding:15px;">
    🛡️ EventGuard | Smart Data Protection System<br>
    Bloom Filter • Validation Engine • SQLite • Streamlit
</div>
""", unsafe_allow_html=True)