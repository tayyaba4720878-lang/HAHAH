import streamlit as st
from db import connect_db
import pandas as pd
import plotly.express as px
from nav import render_sidebar

# ---------------- PAGE CONFIG ----------------
st.set_page_config(page_title="Disaster Dashboard", layout="wide", page_icon="🌍")

# ---------------- GLOBAL CSS (FIXED PADDING) ----------------
st.markdown("""
    <style>
        /* Sidebar Fixes */
        [data-testid="stSidebar"] [data-testid="stSidebarUserContent"] {
            padding-top: 0rem !important;
        }
        [data-testid="stSidebar"] [data-testid="stVerticalBlock"] > div:first-child {
            margin-top: -1.5rem !important;
        }
        [data-testid="stSidebarNav"] {
            display: none;
        }

        /* Main Page Layout Fix - Reduced side padding to prevent overflow */
        .block-container {
            padding: 2rem 2rem 2rem 2rem !important;
            max-width: 98%;
        }

        /* Dashboard Card Styling */
        div[data-testid="metric-container"] {
            background: #111827;
            border-radius: 12px;
            padding: 14px;
            border: 1px solid #1f2937;
        }

        .stPlotlyChart {
            background: #111827;
            border-radius: 12px;
            padding: 10px;
            border: 1px solid #1f2937;
            margin-bottom: 20px;
        }

        html, body {
            font-family: 'Inter', sans-serif;
        }
    </style>
""", unsafe_allow_html=True)

nav = render_sidebar()

# ---------------- LOGIN CHECK ----------------
if not st.session_state.get("logged_in"):
    st.switch_page("pages/login.py")   # ✅ FIXED PATH
    st.stop()
conn = connect_db()

# ---------------- HEADER ----------------
st.title("🌍 Disaster Response Dashboard")
st.markdown("---")

# ---------------- METRICS ----------------
c1, c2, c3 = st.columns(3)
disasters = pd.read_sql("SELECT COUNT(*) c FROM Disaster_Events", conn)
donations = pd.read_sql("SELECT SUM(Amount) c FROM Donations", conn)
casualties = pd.read_sql("SELECT SUM(Casualties) c FROM Impact_Assessments", conn)

c1.metric("🌪 Disasters", int(disasters["c"][0] or 0))
c2.metric("💰 Donations", f"${int(donations['c'][0] or 0):,}")
c3.metric("🧍 Casualties", int(casualties["c"][0] or 0))

st.markdown("---")

# ---------------- IMPACT CHART (VERTICAL STACK) ----------------
impact = pd.read_sql("""
SELECT d.DisasterName, SUM(i.Casualties) AS Casualties, SUM(i.DamageCost) AS Damage
FROM Disaster_Events d
JOIN Impact_Assessments i ON d.DisasterID = i.DisasterID
GROUP BY d.DisasterName
""", conn)

# ---------------- IMPACT CHART ----------------
st.subheader("📊 Damage Cost by Disaster")
fig = px.bar(
    impact, 
    x="DisasterName", 
    y="Damage", 
    color="Damage", 
    template="plotly_dark", 
    color_continuous_scale="Reds",
    labels={"DisasterName": "Disaster Name", "Damage": "Damage Cost ($)"} # Cleans labels
)

# Fix: Force margins to ensure nothing is hidden
fig.update_layout(margin=dict(l=20, r=40, t=20, b=20)) 
st.plotly_chart(fig, use_container_width=True)

# ---------------- DONATION CHART (VERTICAL STACK) ----------------
donation_data = pd.read_sql("""
SELECT d.DisasterName, SUM(do.Amount) AS Donations
FROM Donations do
JOIN Disaster_Events d ON do.DisasterID = d.DisasterID
GROUP BY d.DisasterName
""", conn)

# ---------------- DONATION CHART ----------------
st.subheader("📈 Total Donations by Disaster")
fig2 = px.line(
    donation_data, 
    x="DisasterName", 
    y="Donations", 
    markers=True, 
    template="plotly_dark",
    labels={"DisasterName": "Disaster Name", "Donations": "Total Donations ($)"} # Cleans labels
)
fig2.update_traces(line_color='#00CC96')
fig2.update_layout(margin=dict(l=20, r=40, t=20, b=20))
st.plotly_chart(fig2, use_container_width=True)

# ---------------- TOP CONTRIBUTORS ----------------
st.markdown("---")
st.subheader("🏆 Top Contributors")

top_donors = pd.read_sql("""
    SELECT d.DonorName, SUM(do.Amount) as Total
    FROM Donors d
    JOIN Donations do ON d.DonorID = do.DonorID
    GROUP BY d.DonorName
    ORDER BY Total DESC
    LIMIT 5
""", conn)

# Using st.dataframe instead of st.table for better styling + column renaming
st.dataframe(
    top_donors, 
    use_container_width=True,
    hide_index=True,
    column_config={
        "DonorName": "Donor",
        "Total": st.column_config.NumberColumn(
            "Total Contribution",
            format="$%d"
        )
    }
)

# ---------------- FILTER SYSTEM ----------------
st.markdown("---")
st.subheader("🔍 Filter Disaster by Severity")
col1, col2 = st.columns([2, 1])

with col1:
    severity = st.selectbox("Select Severity Level", ["Low", "Moderate", "High", "Critical"])

query = f"""
SELECT d.DisasterName, s.Level, d.StartDate, d.EndDate
FROM Disaster_Events d
JOIN Severity_Levels s ON d.SeverityID = s.SeverityID
WHERE s.Level = '{severity}'
"""
filtered = pd.read_sql(query, conn)

with col2:
    st.metric("Results Found", len(filtered))

# Renaming headers for the filter results
st.dataframe(
    filtered, 
    use_container_width=True,
    hide_index=True,
    column_config={
        "DisasterName": "Disaster Name",
        "Level": "Severity Level",
        "StartDate": "Start Date",
        "EndDate": "End Date"
    }
)

conn.close()