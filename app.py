import streamlit as st
import plotly.express as px
import pandas as pd
from data_engine import get_ga4_data
from datetime import datetime
from io import BytesIO
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib import colors

# -----------------------------------
# Page Config
# -----------------------------------
st.set_page_config(page_title="SEO Dashboard", layout="wide")

st.title("📊 SEO Analytics Dashboard")

# -----------------------------------
# Sidebar
# -----------------------------------
st.sidebar.header("Filters")

date_range = st.sidebar.selectbox(
    "Select Date Range",
    ["Last 7 Days", "Last 30 Days", "Last 90 Days"]
)

days_map = {
    "Last 7 Days": 7,
    "Last 30 Days": 30,
    "Last 90 Days": 90
}

selected_days = days_map[date_range]

# -----------------------------------
# Cached Data Loading
# -----------------------------------
@st.cache_data(ttl=3600)
def load_data(days):
    return get_ga4_data(days)

with st.spinner("Fetching GA4 Data..."):
    df_time, df_pages, previous_sessions, df_channels, df_devices = load_data(selected_days)

# -----------------------------------
# Demo Mode (Safe Schema)
# -----------------------------------
if df_time.empty:
    dates = pd.date_range(end=pd.Timestamp.today(), periods=selected_days)
    df_time = pd.DataFrame({
        "date": dates,
        "sessions": [20 + i % 10 for i in range(selected_days)],
        "users": [15 + i % 8 for i in range(selected_days)],
        "engagement_rate": [55 + (i % 5) * 2 for i in range(selected_days)]
    })
    previous_sessions = int(df_time["sessions"].sum() * 0.85)

if df_pages.empty:
    df_pages = pd.DataFrame({
        "pagePath": ["/", "/blog", "/contact", "/about", "/services"],
        "sessions": [120, 95, 60, 40, 30]
    })

if df_channels.empty:
    df_channels = pd.DataFrame({
        "channel": ["Organic Search", "Direct", "Referral"],
        "sessions": [300, 150, 80]
    })

if df_devices.empty:
    df_devices = pd.DataFrame({
        "device": ["mobile", "desktop", "tablet"],
        "sessions": [400, 200, 50]
    })

# -----------------------------------
# Growth Calculation
# -----------------------------------
total_sessions = df_time["sessions"].sum()

growth = (
    ((total_sessions - previous_sessions) / previous_sessions) * 100
    if previous_sessions > 0 else 0
)
growth = round(growth, 2)

# -----------------------------------
# KPI Section
# -----------------------------------
total_users = df_time["users"].sum()
avg_engagement = round(df_time["engagement_rate"].mean(), 2)

col1, col2, col3, col4 = st.columns(4)

col1.metric(
    label=f"Total Sessions ({date_range})",
    value=int(total_sessions),
    delta=f"{growth}% vs previous period",
    delta_color="normal" if growth >= 0 else "inverse"
)

col2.metric("Total Users", int(total_users))
col3.metric("Avg Engagement Rate", f"{avg_engagement}%")
col4.metric("Number of Pages", len(df_pages))

st.divider()

# -----------------------------------
# Sessions Over Time Chart
# -----------------------------------
df_time["date"] = pd.to_datetime(df_time["date"])

fig_line = px.line(
    df_time,
    x="date",
    y="sessions",
    title="Sessions Over Time",
    markers=True
)

fig_line.update_layout(template="plotly_dark")
st.plotly_chart(fig_line, use_container_width=True)

# -----------------------------------
# Traffic Source Breakdown
# -----------------------------------
st.subheader("📈 Traffic Source Breakdown")

fig_channel = px.pie(
    df_channels,
    names="channel",
    values="sessions",
    title="Traffic by Channel"
)

fig_channel.update_layout(template="plotly_dark")
st.plotly_chart(fig_channel, use_container_width=True)

# -----------------------------------
# Device Breakdown
# -----------------------------------
st.subheader("📱 Device Breakdown")

fig_device = px.bar(
    df_devices,
    x="device",
    y="sessions",
    title="Sessions by Device"
)

fig_device.update_layout(template="plotly_dark")
st.plotly_chart(fig_device, use_container_width=True)

# -----------------------------------
# Top Pages Chart
# -----------------------------------
st.subheader("🏆 Top Pages")

df_pages_sorted = df_pages.sort_values(
    by="sessions", ascending=False
).head(10)

fig_bar = px.bar(
    df_pages_sorted,
    x="sessions",
    y="pagePath",
    orientation="h"
)

fig_bar.update_layout(template="plotly_dark")
st.plotly_chart(fig_bar, use_container_width=True)

# -----------------------------------
# PDF REPORT
# -----------------------------------
def generate_pdf():
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer)
    elements = []
    styles = getSampleStyleSheet()

    elements.append(Paragraph("SEO Performance Report", styles["Heading1"]))
    elements.append(Spacer(1, 12))

    elements.append(Paragraph(f"Date Range: {date_range}", styles["Normal"]))
    elements.append(Paragraph(f"Total Sessions: {total_sessions}", styles["Normal"]))
    elements.append(Paragraph(f"Total Users: {total_users}", styles["Normal"]))
    elements.append(Paragraph(f"Engagement Rate: {avg_engagement}%", styles["Normal"]))
    elements.append(Paragraph(f"Growth: {growth}%", styles["Normal"]))
    elements.append(Spacer(1, 12))

    table_data = [["Page Path", "Sessions"]]
    for _, row in df_pages_sorted.iterrows():
        table_data.append([row["pagePath"], row["sessions"]])

    table = Table(table_data)
    table.setStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
        ('GRID', (0, 0), (-1, -1), 1, colors.black)
    ])

    elements.append(table)
    doc.build(elements)
    buffer.seek(0)
    return buffer

st.divider()
st.subheader("📄 Download Report")

pdf_file = generate_pdf()

st.download_button(
    label="Download SEO Report (PDF)",
    data=pdf_file,
    file_name=f"seo_report_{datetime.today().date()}.pdf",
    mime="application/pdf"
)
