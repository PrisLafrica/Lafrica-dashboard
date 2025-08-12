import streamlit as st
import pandas as pd
import plotly.express as px
from datetime import datetime
from PIL import Image

# --- PAGE CONFIG ---
st.set_page_config(layout="wide", page_title="LAFRICA Dashboard")

# --- STICKY HEADER CSS ---
st.markdown("""
    <style>
    .sticky-header {
        position: sticky;
        top: 0;
        z-index: 999;
        background-color: white;
        padding-top: 10px;
        padding-bottom: 10px;
        border-bottom: 2px solid #ddd;
    }
    </style>
""", unsafe_allow_html=True)

# --- LOGO & TAGLINE HEADER ---
st.markdown('<div class="sticky-header">', unsafe_allow_html=True)
col_logo, col_tagline = st.columns([1, 3])
with col_logo:
    try:
        logo = Image.open("image logo.png")
        st.image(logo, width=100)
    except Exception:
        st.write("LAFRICA")
with col_tagline:
    try:
        tagline = Image.open("image.png")
        st.image(tagline, use_container_width=True)
    except Exception:
        st.write("Energy • Mining • Logistics • Agribusiness • ICT • Petroleum & Gas")
st.markdown('</div>', unsafe_allow_html=True)

# --- SMALL HELPERS ---
def coerce_dates(df, cols):
    for c in cols:
        if c in df.columns:
            df[c] = pd.to_datetime(df[c], errors="coerce")
    return df

def pick_sector_column(df):
    for cand in ["Sector", "Department", "Division", "Business Unit"]:
        if cand in df.columns:
            return cand
    return None

def sector_filter_frame(df, sector_name, sector_col):
    if sector_col is None:
        return None
    mask = df[sector_col].astype(str).str.lower().str.contains(sector_name.lower(), na=False)
    out = df[mask].copy()
    return out if not out.empty else None

def date_range_filter_ui(df, start_col, end_col, key_prefix=""):
    if start_col not in df.columns or end_col not in df.columns:
        return df, None
    min_date = pd.to_datetime(df[start_col]).min()
    max_date = pd.to_datetime(df[end_col]).max()
    if pd.isna(min_date) or pd.isna(max_date):
        return df, None
    st.sidebar.markdown("#### Date Range")
    rng = st.sidebar.date_input(
        "Filter by date range",
        value=(min_date.date(), max_date.date()),
        key=f"{key_prefix}_date_range",
    )
    if isinstance(rng, tuple) and len(rng) == 2:
        start, finish = pd.to_datetime(rng[0]), pd.to_datetime(rng[1])
        m1 = (df[start_col] >= start) | df[start_col].isna()
        m2 = (df[end_col] <= finish) | df[end_col].isna()
        df = df[m1 & m2]
        return df, (start, finish)
    return df, None

def status_progress(value):
    if not isinstance(value, str):
        return 0.0
    v = value.strip().lower()
    if v in {"complete", "completed", "done"}:
        return 1.0
    if v in {"in progress", "ongoing", "active"}:
        return 0.55
    if v in {"blocked", "on hold"}:
        return 0.25
    return 0.0

def status_pie(df, title="Project Status Breakdown"):
    if "Status" in df.columns and not df["Status"].dropna().empty:
        fig = px.pie(df, names="Status", title=title)
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("No 'Status' data available for pie chart.")

def weekly_starts_line(df, start_col="Start Date", title="Weekly Activity Starts"):
    if start_col in df.columns:
        tmp = df.copy()
        tmp["Week"] = tmp[start_col].dt.to_period("W").apply(lambda r: r.start_time)
        tmp = tmp.dropna(subset=["Week"])
        if not tmp.empty:
            weekly = tmp.groupby("Week").size().reset_index(name="Tasks Started")
            fig = px.line(weekly, x="Week", y="Tasks Started", markers=True, title=title)
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No dated rows to plot weekly trend.")
    else:
        st.info(f"Column '{start_col}' not found for weekly trend.")

def gantt_chart(df, start_col="Start Date", end_col="End Date", task_col="Task", color_col="Priority"):
    required = {start_col, end_col, task_col}
    if not required.issubset(df.columns):
        st.info(f"Gantt requires columns: {required}.")
        return
    try:
        fig = px.timeline(df, x_start=start_col, x_end=end_col, y=task_col, color=color_col if color_col in df.columns else None)
        fig.update_yaxes(autorange="reversed")
        st.plotly_chart(fig, use_container_width=True)
    except Exception as e:
        st.warning(f"Could not generate Gantt chart. {e}")

def status_by_team_bar(df):
    if "Status" in df.columns and "Team" in df.columns and not df.empty:
        counts = df.groupby(["Team", "Status"]).size().reset_index(name="Count")
        fig = px.bar(counts, x="Team", y="Count", color="Status", barmode="group", title="Task Status by Team")
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("Need 'Team' and 'Status' columns for Status by Team chart.")

def progress_list(df):
    st.markdown("### Task Progress")
    task_col = "Task" if "Task" in df.columns else df.columns[0]
    prog_col = None
    for c in ["Progress", "Progress %", "Percent Complete", "Completion"]:
        if c in df.columns:
            prog_col = c
            break
    sample = df.head(12) if len(df) > 12 else df
    for _, row in sample.iterrows():
        task = str(row.get(task_col, "Task"))
        if prog_col:
            try:
                pct = float(row.get(prog_col)) / (100.0 if float(row.get(prog_col)) > 1.5 else 1.0)
            except Exception:
                pct = status_progress(row.get("Status"))
        else:
            pct = status_progress(row.get("Status"))
        st.write(f"**{task}**")
        st.progress(min(max(pct, 0.0), 1.0))

# --- LOAD DATA ---
try:
    lafrica_sheets = pd.read_excel("LAfrica_Group_Gantt_Chart_2024_2025.xlsx", sheet_name=None)
    df_overview = pd.concat(lafrica_sheets.values(), ignore_index=True)
    df_overview = coerce_dates(df_overview, ["Start Date", "End Date"])
except FileNotFoundError:
    st.error("❌ LAfrica_Group_Gantt_Chart_2024_2025.xlsx not found.")
    st.stop()

try:
    df_master = pd.read_excel("MASTER_SCHEDULE_Final_With_Priority.xlsx")
    df_master = coerce_dates(df_master, ["Start Date", "Finish Date"])
except FileNotFoundError:
    st.error("❌ MASTER_SCHEDULE_Final_With_Priority.xlsx not found.")
    st.stop()

sector_col_overview = pick_sector_column(df_overview)
sector_col_master = pick_sector_column(df_master)

# --- TAB BAR ---
tabs = st.tabs([
    "📊 Overview",
    "⚡ Energy",
    "⛏️ Mining",
    "🚚 Logistics",
    "🌾 Agribusiness",
    "💻 ICT",
    "🛢️ Petroleum & Gas",
])

# --- OVERVIEW TAB ---
with tabs[0]:
    st.title("📊 Overview – LAFRICA Projects (Gantt Summary)")
    col1, col2, col3 = st.columns(3)
    col1.metric("Total Activities", len(df_overview))
    col2.metric("Completed", len(df_overview[df_overview.get("Status", pd.Series()).astype(str).str.lower().isin(["complete", "completed", "done"])]))
    col3.metric("In Progress", len(df_overview[df_overview.get("Status", pd.Series()).astype(str).str.lower().eq("in progress")]))
    st.markdown("### Status Distribution")
    status_pie(df_overview)
    st.markdown("### Weekly Activity Starts")
    weekly_starts_line(df_overview, start_col="Start Date")
    st.markdown("### Gantt Timeline")
    gantt_chart(df_overview, start_col="Start Date", end_col="End Date", task_col="Task", color_col="Priority")

# --- FILTERS ---
def detailed_filters(base_df, key_prefix=""):
    st.sidebar.header("Filters")
    out = base_df.copy()
    if "Status" in out.columns:
        status = st.sidebar.multiselect("Status", sorted(out["Status"].dropna().astype(str).unique()), key=f"{key_prefix}_status")
        if status: out = out[out["Status"].astype(str).isin(status)]
    if "Team" in out.columns:
        team = st.sidebar.multiselect("Team", sorted(out["Team"].dropna().astype(str).unique()), key=f"{key_prefix}_team")
        if team: out = out[out["Team"].astype(str).isin(team)]
    if "Region" in out.columns:
        region = st.sidebar.multiselect("Region", sorted(out["Region"].dropna().astype(str).unique()), key=f"{key_prefix}_region")
        if region: out = out[out["Region"].astype(str).isin(region)]
    if "Department" in out.columns:
        dept = st.sidebar.multiselect("Department", sorted(out["Department"].dropna().astype(str).unique()), key=f"{key_prefix}_dept")
        if dept: out = out[out["Department"].astype(str).isin(dept)]
    if "Priority" in out.columns:
        prio = st.sidebar.multiselect("Priority", sorted(out["Priority"].dropna().astype(str).unique()), key=f"{key_prefix}_prio")
        if prio: out = out[out["Priority"].astype(str).isin(prio)]
    out, _ = date_range_filter_ui(out, "Start Date", "Finish Date", key_prefix=key_prefix)
    overdue_only = st.sidebar.checkbox("Show only overdue (Finish < today)", key=f"{key_prefix}_overdue")
    if overdue_only and "Finish Date" in out.columns:
        today = pd.to_datetime("today").normalize()
        out = out[out["Finish Date"] < today]
    return out

def sector_tab(title, sector_key):
    st.header(title)
    df_o = sector_filter_frame(df_overview, sector_key, sector_col_overview) or df_overview.head(0)
    df_d = sector_filter_frame(df_master, sector_key, sector_col_master) or df_master.head(0)
    filtered = detailed_filters(df_d, key_prefix=sector_key.replace(" ", "_").lower())
    c1, c2, c3 = st.columns(3)
    c1.metric("Activities", len(filtered))
    c2.metric("Completed", len(filtered[filtered.get("Status", pd.Series()).astype(str).str.lower().isin(["complete","completed","done"])]))
    c3.metric("In Progress", len(filtered[filtered.get("Status", pd.Series()).astype(str).str.lower().eq("in progress")]))
    st.markdown("### Status Distribution")
    status_pie(filtered if not filtered.empty else df_o)
    st.markdown("### Weekly Activity Starts")
    weekly_starts_line(df_o if not df_o.empty else filtered, start_col="Start Date")
    st.markdown("### Sector Timeline (Gantt)")
    source_for_gantt = df_o if not df_o.empty else filtered
    gantt_chart(source_for_gantt, start_col="Start Date" if "Start Date" in source_for_gantt.columns else "Start", end_col="End Date" if "End Date" in source_for_gantt.columns else "Finish Date", task_col="Task" if "Task" in source_for_gantt.columns else source_for_gantt.columns[0], color_col="Priority" if "Priority" in source_for_gantt.columns else None)
    st.markdown("### Detailed Table")
    st.dataframe(filtered if not filtered.empty else df_d, use_container_width=True)
    st.markdown("---")
    status_by_team_bar(filtered if not filtered.empty else df_d)
    st.markdown("---")
    progress_list(filtered if not filtered.empty else df_d)

# --- SECTOR TABS ---
with tabs[1]: sector_tab("⚡ Energy", "Energy")
with tabs[2]: sector_tab("⛏️ Mining", "Mining")
with tabs[3]: sector_tab("🚚 Logistics", "Logistics")
with tabs[4]: sector_tab("🌾 Agribusiness", "Agribusiness")
with tabs[5]: sector_tab("💻 ICT", "ICT")
with tabs[6]: sector_tab("🛢️ Petroleum & Gas", "Petroleum and Gas")

# FOOTER
st.caption(f"🕒 Last updated: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
