import streamlit as st
import pandas as pd
import plotly.express as px
from datetime import datetime
from PIL import Image

# --- PAGE CONFIG ---
st.set_page_config(layout="wide", page_title="LAFRICA Energy Dashboard")

# --- TABS ---
tab1, tab2 = st.tabs(["📊 Overview - LAFRICA Projects", "📁 Detailed View"])

# --- LOGO & TAGLINE ---
col_logo, col_tagline = st.columns([1, 3])
with col_logo:
    logo = Image.open("image logo.png")
    st.image(logo, width=100)
with col_tagline:
    tagline = Image.open("image.png")
    st.image(tagline, use_container_width=True)

with tab1:
    # --- LOAD OVERVIEW DATA ---
    try:
        lafrica_sheets = pd.read_excel("LAfrica_Group_Gantt_Chart_2024_2025.xlsx", sheet_name=None)
        df_overview = pd.concat(lafrica_sheets.values(), ignore_index=True)
        df_overview["Start Date"] = pd.to_datetime(df_overview["Start Date"], errors="coerce")
        df_overview["End Date"] = pd.to_datetime(df_overview["End Date"], errors="coerce")
    except FileNotFoundError:
        st.error("❌ LAfrica_Group_Gantt_Chart_2024_2025.xlsx not found.")
        st.stop()

    st.title("📊 Overview – LAFRICA Projects (Gantt Summary)")

    # --- METRICS ---
    st.subheader("Key Metrics")
    col1, col2, col3 = st.columns(3)
    col1.metric("Total Activities", len(df_overview))
    col2.metric("Completed", len(df_overview[df_overview["Status"] == "Complete"]))
    col3.metric("In Progress", len(df_overview[df_overview["Status"] == "In Progress"]))

    # --- PIE CHART ---
    if "Status" in df_overview.columns:
        st.markdown("### Status Distribution")
        pie_fig = px.pie(df_overview, names="Status", title="Project Status Breakdown")
        st.plotly_chart(pie_fig, use_container_width=True)

    # --- WEEKLY LINE CHART ---
    st.markdown("### Weekly Activity Starts")
    if "Start Date" in df_overview.columns:
        df_overview["Week"] = df_overview["Start Date"].dt.to_period("W").apply(lambda r: r.start_time)
        weekly_summary = df_overview.groupby("Week").size().reset_index(name="Tasks Started")
        line_fig = px.line(weekly_summary, x="Week", y="Tasks Started", markers=True)
        st.plotly_chart(line_fig, use_container_width=True)

    # --- GANTT CHART ---
    st.markdown("### Gantt Timeline")
    try:
        gantt = px.timeline(
            df_overview,
            x_start="Start Date",
            x_end="End Date",
            y="Task",
            color="Priority"
        )
        gantt.update_yaxes(autorange="reversed")
        st.plotly_chart(gantt, use_container_width=True)
    except Exception as e:
        st.warning(f"Could not generate Gantt chart. {e}")

with tab2:
    # --- LOAD MASTER DATA ---
    st.title("📁 Detailed View – MASTER Project Tracker")
    try:
        df = pd.read_excel("MASTER_SCHEDULE_Final_With_Priority.xlsx")
        df["Start Date"] = pd.to_datetime(df["Start Date"], errors="coerce")
        df["Finish Date"] = pd.to_datetime(df["Finish Date"], errors="coerce")
    except FileNotFoundError:
        st.error("❌ MASTER_SCHEDULE_Final_With_Priority.xlsx not found.")
        st.stop()

    # --- SIDEBAR FILTERS ---
    st.sidebar.header("Filters")
    status = st.sidebar.multiselect("Filter by Status", df.get("Status", pd.Series()).dropna().unique())
    team = st.sidebar.multiselect("Filter by Team", df["Team"].dropna().unique())
    region = st.sidebar.multiselect("Filter by Region", ["Harare", "Hwange", "Bulawayo"])
    department = st.sidebar.multiselect("Filter by Department", df["Department"].dropna().unique())
    priority = st.sidebar.multiselect("Filter by Priority", df["Priority"].dropna().unique())
    start_date = st.sidebar.date_input("Start Date Range", [])
    end_date = st.sidebar.date_input("End Date Range", [])
    overdue_only = st.sidebar.checkbox("Show only overdue tasks (Finish Date < today)")

    # --- APPLY FILTERS ---
    filtered_df = df.copy()
    if status:
        filtered_df = filtered_df[filtered_df["Status"].isin(status)]
    if team:
        filtered_df = filtered_df[filtered_df["Team"].isin(team)]
    if region:
        filtered_df = filtered_df[filtered_df["Region"].isin(region)]
    if department:
        filtered_df = filtered_df[filtered_df["Department"].isin(department)]
    if priority:
        filtered_df = filtered_df[filtered_df["Priority"].isin(priority)]
    if start_date:
        filtered_df = filtered_df[filtered_df["Start Date"] >= pd.to_datetime(start_date[0])]
    if end_date:
        filtered_df = filtered_df[filtered_df["Finish Date"] <= pd.to_datetime(end_date[0])]
    if overdue_only:
        today = pd.to_datetime("today").normalize()
        filtered_df = filtered_df[filtered_df["Finish Date"] < today]

    # --- DOWNLOAD BUTTON ---
    st.sidebar.markdown("---")
    @st.cache_data
    def convert_df_to_excel(df):
        from io import BytesIO
        output = BytesIO()
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            df.to_excel(writer, index=False, sheet_name='Filtered_Data')
        output.seek(0)
        return output

    excel_data = convert_df_to_excel(filtered_df)
    st.sidebar.download_button(
        label="Download Filtered Excel",
        data=excel_data,
        file_name="Filtered_Project_Data.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )

    # --- TABLE ---
    st.subheader("Filtered Project Schedule")
    st.dataframe(filtered_df, use_container_width=True)

    # --- STATUS BY TEAM ---
    st.markdown("### Task Status by Team")
    if "Status" in filtered_df.columns and "Team" in filtered_df.columns:
        status_team_count = filtered_df.groupby(["Team", "Status"]).size().reset_index(name="Count")
        bar_fig = px.bar(status_team_count, x="Team", y="Count", color="Status", barmode="group")
        st.plotly_chart(bar_fig, use_container_width=True)
        st.markdown("---")
st.caption(f"🕒 Last updated: {datetime.now().strftime('%Y-%m-%d %H:%M')}")