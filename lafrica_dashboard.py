import streamlit as st
import pandas as pd
import plotly.express as px
from datetime import datetime
from PIL import Image

# ===== App config =====
st.set_page_config(layout="wide", page_title="LAFRICA Dashboard")

# Sticky header CSS
st.markdown("""
<style>
.sticky-header{
  position: sticky; top: 0; z-index: 999; background: white;
  padding: 10px 0 10px 0; border-bottom: 2px solid #eee;
}
</style>
""", unsafe_allow_html=True)

# ===== Header (logo + tagline) =====
st.markdown('<div class="sticky-header">', unsafe_allow_html=True)
c1, c2 = st.columns([1,3])
with c1:
    try:
        st.image(Image.open("image logo.png"), width=100)
    except Exception:
        st.write("LAFRICA")
with c2:
    try:
        st.image(Image.open("image.png"), use_container_width=True)
    except Exception:
        st.write("Energy • Mining • Logistics • Agribusiness • ICT • Petroleum & Gas")
st.markdown('</div>', unsafe_allow_html=True)

# ===== Helpers =====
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
    """Return only rows whose sector_col contains sector_name (case-insensitive)."""
    if sector_col is None or df.empty:
        return None
    mask = df[sector_col].astype(str).str.lower().str.contains(sector_name.lower(), na=False)
    out = df[mask].copy()
    return out if not out.empty else None

def unique_clean(series):
    """Unique, stripped, sorted strings for filter choices."""
    return sorted(pd.unique(series.dropna().astype(str).str.strip()))

def apply_filters_inline(df, key_prefix=""):
    """Render filters INSIDE the tab (not sidebar). Returns filtered df."""
    if df.empty:
        return df

    with st.expander("Filters", expanded=False):
        cols = st.columns(5)

        # Status
        if "Status" in df.columns:
            choices = unique_clean(df["Status"])
            sel = cols[0].multiselect("Status", choices, key=f"{key_prefix}_status")
        else:
            sel = []
        # Team
        if "Team" in df.columns:
            choices_t = unique_clean(df["Team"])
            sel_team = cols[1].multiselect("Team", choices_t, key=f"{key_prefix}_team")
        else:
            sel_team = []
        # Region
        if "Region" in df.columns:
            choices_r = unique_clean(df["Region"])
            sel_region = cols[2].multiselect("Region", choices_r, key=f"{key_prefix}_region")
        else:
            sel_region = []
        # Department
        if "Department" in df.columns:
            choices_d = unique_clean(df["Department"])
            sel_dept = cols[3].multiselect("Department", choices_d, key=f"{key_prefix}_dept")
        else:
            sel_dept = []
        # Priority
        if "Priority" in df.columns:
            choices_p = unique_clean(df["Priority"])
            sel_prio = cols[4].multiselect("Priority", choices_p, key=f"{key_prefix}_prio")
        else:
            sel_prio = []

        # Date range (Start/Finish) on a new row
        start_col = "Start Date" if "Start Date" in df.columns else None
        finish_col = "Finish Date" if "Finish Date" in df.columns else None

        if start_col and finish_col:
            cA, cB, cC = st.columns([2,2,1])
            min_date = pd.to_datetime(df[start_col]).min()
            max_date = pd.to_datetime(df[finish_col]).max()
            if pd.notna(min_date) and pd.notna(max_date):
                dr = cA.date_input(
                    "Date Range",
                    value=(min_date.date(), max_date.date()),
                    key=f"{key_prefix}_dr",
                )
            else:
                dr = None
            overdue_only = cB.checkbox("Overdue only (Finish < today)", key=f"{key_prefix}_over")
        else:
            dr = None
            overdue_only = False

    # ---- Apply filters ----
    out = df.copy()
    if "Status" in out.columns and sel:
        out = out[out["Status"].astype(str).str.strip().isin(sel)]
    if "Team" in out.columns and sel_team:
        out = out[out["Team"].astype(str).str.strip().isin(sel_team)]
    if "Region" in out.columns and sel_region:
        out = out[out["Region"].astype(str).str.strip().isin(sel_region)]
    if "Department" in out.columns and sel_dept:
        out = out[out["Department"].astype(str).str.strip().isin(sel_dept)]
    if "Priority" in out.columns and sel_prio:
        out = out[out["Priority"].astype(str).str.strip().isin(sel_prio)]

    if start_col and finish_col and isinstance(dr, tuple) and len(dr) == 2:
        start, finish = pd.to_datetime(dr[0]), pd.to_datetime(dr[1])
        m1 = (out[start_col] >= start) | out[start_col].isna()
        m2 = (out[finish_col] <= finish) | out[finish_col].isna()
        out = out[m1 & m2]

    if overdue_only and finish_col in out.columns:
        today = pd.to_datetime("today").normalize()
        out = out[out[finish_col] < today]

    return out

def status_progress(value):
    if not isinstance(value, str):
        return 0.0
    v = value.strip().lower()
    if v in {"complete", "completed", "done"}: return 1.0
    if v in {"in progress", "ongoing", "active"}: return 0.55
    if v in {"blocked", "on hold"}: return 0.25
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
    need = {start_col, end_col, task_col}
    if not need.issubset(df.columns):
        st.info(f"Gantt requires columns: {need}.")
        return
    try:
        fig = px.timeline(df, x_start=start_col, x_end=end_col, y=task_col,
                          color=color_col if color_col in df.columns else None)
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
    if df.empty: 
        st.info("No tasks to show.")
        return
    task_col = "Task" if "Task" in df.columns else df.columns[0]
    prog_col = next((c for c in ["Progress","Progress %","Percent Complete","Completion"] if c in df.columns), None)
    sample = df.head(12) if len(df) > 12 else df
    for _, row in sample.iterrows():
        task = str(row.get(task_col, "Task"))
        if prog_col:
            try:
                raw = float(row.get(prog_col))
                pct = raw / (100.0 if raw > 1.5 else 1.0)
            except Exception:
                pct = status_progress(row.get("Status"))
        else:
            pct = status_progress(row.get("Status"))
        st.write(f"**{task}**")
        st.progress(min(max(pct, 0.0), 1.0))

# ===== Load data =====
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

# ===== Tabs =====
tabs = st.tabs([
    "📊 Overview",
    "⚡ Energy",
    "⛏️ Mining",
    "🚚 Logistics",
    "🌾 Agribusiness",
    "💻 ICT",
    "🛢️ Petroleum & Gas",
])

# ===== Overview =====
with tabs[0]:
    st.title("📊 Overview – LAFRICA Projects (Gantt Summary)")
    k1, k2, k3 = st.columns(3)
    k1.metric("Total Activities", len(df_overview))
    k2.metric("Completed", len(df_overview[df_overview.get("Status", pd.Series()).astype(str).str.lower().isin(["complete","completed","done"])]))
    k3.metric("In Progress", len(df_overview[df_overview.get("Status", pd.Series()).astype(str).str.lower().eq("in progress")]))

    st.markdown("### Status Distribution")
    status_pie(df_overview)

    st.markdown("### Weekly Activity Starts")
    weekly_starts_line(df_overview, start_col="Start Date")

    st.markdown("### Gantt Timeline")
    gantt_chart(df_overview, start_col="Start Date", end_col="End Date", task_col="Task", color_col="Priority")

# ===== Sector tab renderer =====
def sector_tab(title, sector_key):
    st.header(title)

    # Safe sector subsets (no boolean 'or' with DataFrames)
    df_o = sector_filter_frame(df_overview, sector_key, sector_col_overview)
    if df_o is None:
        df_o = df_overview.head(0)

    df_d = sector_filter_frame(df_master, sector_key, sector_col_master)
    if df_d is None:
        df_d = df_master.head(0)

    # Filters INSIDE the tab
    filtered = apply_filters_inline(df_d, key_prefix=sector_key.replace(" ", "_").lower())

    # KPIs
    c1, c2, c3 = st.columns(3)
    c1.metric("Activities", len(filtered))
    c2.metric("Completed", len(filtered[filtered.get("Status", pd.Series()).astype(str).str.lower().isin(["complete","completed","done"])]))
    c3.metric("In Progress", len(filtered[filtered.get("Status", pd.Series()).astype(str).str.lower().eq("in progress")]))

    # Charts
    st.markdown("### Status Distribution")
    status_pie(filtered if not filtered.empty else df_o)

    st.markdown("### Weekly Activity Starts")
    weekly_starts_line(df_o if not df_o.empty else filtered, start_col="Start Date")

    st.markdown("### Sector Timeline (Gantt)")
    source_for_gantt = df_o if not df_o.empty else filtered
    gantt_chart(
        source_for_gantt,
        start_col="Start Date" if "Start Date" in source_for_gantt.columns else ("Start" if "Start" in source_for_gantt.columns else list(source_for_gantt.columns)[0]),
        end_col="End Date" if "End Date" in source_for_gantt.columns else ("Finish Date" if "Finish Date" in source_for_gantt.columns else list(source_for_gantt.columns)[0]),
        task_col="Task" if "Task" in source_for_gantt.columns else list(source_for_gantt.columns)[0],
        color_col="Priority" if "Priority" in source_for_gantt.columns else None
    )

    st.markdown("### Detailed Table")
    st.dataframe(filtered if not filtered.empty else df_d, use_container_width=True)

    st.markdown("---")
    status_by_team_bar(filtered if not filtered.empty else df_d)

    st.markdown("---")
    progress_list(filtered if not filtered.empty else df_d)

# ===== Sector tabs =====
with tabs[1]: sector_tab("⚡ Energy", "Energy")
with tabs[2]: sector_tab("⛏️ Mining", "Mining")
with tabs[3]: sector_tab("🚚 Logistics", "Logistics")
with tabs[4]: sector_tab("🌾 Agribusiness", "Agribusiness")
with tabs[5]: sector_tab("💻 ICT", "ICT")
with tabs[6]: sector_tab("🛢️ Petroleum & Gas", "Petroleum and Gas")

# Footer
st.caption(f"🕒 Last updated: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
