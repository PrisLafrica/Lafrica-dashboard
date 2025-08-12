import streamlit as st
import pandas as pd
import plotly.express as px
from datetime import datetime, timedelta
from PIL import Image
from io import BytesIO

# ========= PAGE CONFIG =========
st.set_page_config(layout="wide", page_title="LAFRICA Dashboard")

# ========= STICKY HEADER =========
st.markdown("""
<style>
.sticky-header{
  position: sticky; top: 0; z-index: 999; background: white;
  padding: 10px 0; border-bottom: 2px solid #eee;
}
</style>
""", unsafe_allow_html=True)

st.markdown('<div class="sticky-header">', unsafe_allow_html=True)
col_logo, col_tagline = st.columns([1,3])
with col_logo:
    try:
        st.image(Image.open("image logo.png"), width=100)
    except Exception:
        st.write("LAFRICA")
with col_tagline:
    try:
        st.image(Image.open("image.png"), use_container_width=True)
    except Exception:
        st.write("Energy • Mining • Logistics • Agribusiness • ICT • Petroleum & Gas")
st.markdown('</div>', unsafe_allow_html=True)

# ========= HELPERS =========
def coerce_dates(df, cols):
    for c in cols:
        if c in df.columns:
            df[c] = pd.to_datetime(df[c], errors="coerce")
    return df

def unique_clean(series):
    try:
        return sorted(pd.unique(series.dropna().astype(str).str.strip()))
    except Exception:
        return []

def status_progress(value):
    if not isinstance(value, str):
        return 0.0
    v = value.strip().lower()
    if v in {"complete","completed","done"}: return 1.0
    if v in {"in progress","ongoing","active"}: return 0.55
    if v in {"blocked","on hold"}: return 0.25
    return 0.0

@st.cache_data
def load_overview(path: str):
    sheets = pd.read_excel(path, sheet_name=None)
    if not sheets:
        return pd.DataFrame()
    df = pd.concat(sheets.values(), ignore_index=True)
    df = coerce_dates(df, ["Start Date","End Date"])
    return df

@st.cache_data
def load_master(path: str):
    df = pd.read_excel(path, sheet_name="Master")
    df = coerce_dates(df, ["Start Date","Finish Date"])
    return df

def pick_sector_column(df):
    for cand in ["Sector","Department","Division","Business Unit"]:
        if cand in df.columns:
            return cand
    return None

def filter_by_sector(df, sector_key, sector_col):
    if df is None or df.empty or sector_col is None:
        return df.head(0)
    mask = df[sector_col].astype(str).str.lower().str.contains(sector_key.lower(), na=False)
    sub = df[mask].copy()
    return sub if not sub.empty else df.head(0)

@st.cache_data
def df_to_excel_bytes(df: pd.DataFrame, sheet_name: str = "Data") -> bytes:
    output = BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name=sheet_name)
    output.seek(0)
    return output.read()

def status_pie(df, title="Project Status Breakdown"):
    if df is None or df.empty or "Status" not in df.columns:
        st.info("No status data to chart.")
        return
    fig = px.pie(df, names="Status", title=title)
    st.plotly_chart(fig, use_container_width=True)

def weekly_starts_finishes(df, title="Weekly Starts & Finishes"):
    if df is None or df.empty or "Start Date" not in df.columns:
        st.info("No dated rows to chart weekly trends.")
        return
    tmp = df.copy()
    tmp["StartW"] = tmp["Start Date"].dt.to_period("W").apply(lambda r: r.start_time)
    finish_col = "Finish Date" if "Finish Date" in tmp.columns else ("End Date" if "End Date" in tmp.columns else None)
    if finish_col:
        tmp["FinishW"] = tmp[finish_col].dt.to_period("W").apply(lambda r: r.start_time)
    starts = tmp.dropna(subset=["StartW"]).groupby("StartW").size().reset_index(name="Count")
    starts["Type"] = "Starts"
    series = [starts]
    if finish_col:
        finishes = tmp.dropna(subset=["FinishW"]).groupby("FinishW").size().reset_index(name="Count")
        finishes.rename(columns={"FinishW":"StartW"}, inplace=True)
        finishes["Type"] = "Finishes"
        series.append(finishes)
    plot = pd.concat(series, ignore_index=True) if series else pd.DataFrame(columns=["StartW","Count","Type"])
    if plot.empty:
        st.info("No weekly data to display.")
        return
    fig = px.line(plot, x="StartW", y="Count", color="Type", markers=True, title=title)
    st.plotly_chart(fig, use_container_width=True)

def gantt_chart(df, start_col="Start Date", end_col=None, task_col="Task", color_col="Priority"):
    if df is None or df.empty:
        st.info("No data for timeline.")
        return
    if start_col not in df.columns:
        st.info(f"Gantt needs '{start_col}'.")
        return
    end_col = end_col or ("Finish Date" if "Finish Date" in df.columns else ("End Date" if "End Date" in df.columns else None))
    if end_col is None or task_col not in df.columns:
        st.info("Gantt requires Start/Finish (or End) dates and a Task column.")
        return
    try:
        fig = px.timeline(df, x_start=start_col, x_end=end_col, y=task_col, color=color_col if color_col in df.columns else None)
        fig.update_yaxes(autorange="reversed")
        st.plotly_chart(fig, use_container_width=True)
    except Exception as e:
        st.warning(f"Could not render Gantt: {e}")

def group_bar(df, by="Team", title_prefix="Tasks by "):
    if df is None or df.empty or by not in df.columns:
        st.info(f"No '{by}' data to group.")
        return
    dfg = df.groupby([by, "Status"], dropna=False).size().reset_index(name="Count")
    fig = px.bar(dfg, x=by, y="Count", color="Status", barmode="group", title=f"{title_prefix}{by}")
    st.plotly_chart(fig, use_container_width=True)

def progress_list(df):
    st.markdown("### Task Progress")
    if df is None or df.empty:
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

def burndown_from_master(df_master_sector, title="Burndown (Planned vs Actual)"):
    if df_master_sector is None or df_master_sector.empty:
        st.info("No master data for burndown.")
        return
    if "Start Date" not in df_master_sector.columns or "Finish Date" not in df_master_sector.columns:
        st.info("Burndown needs Start Date and Finish Date in Master.")
        return

    df = df_master_sector.copy()
    start = pd.to_datetime(df["Start Date"]).min()
    end = pd.to_datetime(df["Finish Date"]).max()
    if pd.isna(start) or pd.isna(end):
        st.info("Not enough dates to compute burndown.")
        return

    days = (end - start).days
    step = 1 if days <= 90 else 3
    timeline = [start + timedelta(days=i) for i in range(0, days + 1, step)]
    total = len(df)

    def planned_remaining(day):
        planned_done = (df["Finish Date"] <= day).sum()
        return total - planned_done

    def actual_remaining(day):
        if "Status" in df.columns:
            done_mask = df["Status"].astype(str).str.lower().isin(["complete","completed","done"])
            done_by_day = (done_mask & (df["Finish Date"] <= day)).sum()
        else:
            done_by_day = (df["Finish Date"] <= day).sum()
        return total - done_by_day

    series = pd.DataFrame({
        "Date": timeline,
        "Planned Remaining": [planned_remaining(d) for d in timeline],
        "Actual Remaining": [actual_remaining(d) for d in timeline],
    })
    longf = series.melt(id_vars="Date", value_vars=["Planned Remaining","Actual Remaining"], var_name="Series", value_name="Remaining")
    fig = px.line(longf, x="Date", y="Remaining", color="Series", markers=True, title=title)
    st.plotly_chart(fig, use_container_width=True)

def apply_filters_inline(df, key_prefix=""):
    """Filters INSIDE the tab (expander). Returns filtered df."""
    if df is None or df.empty:
        return df

    with st.expander("Filters", expanded=False):
        c = st.columns(5)
        sel_status = c[0].multiselect("Status", unique_clean(df["Status"]) if "Status" in df.columns else [],
                                      key=f"{key_prefix}_status")
        sel_team = c[1].multiselect("Team", unique_clean(df["Team"]) if "Team" in df.columns else [],
                                    key=f"{key_prefix}_team")
        sel_region = c[2].multiselect("Region", unique_clean(df["Region"]) if "Region" in df.columns else [],
                                      key=f"{key_prefix}_region")
        sel_dept = c[3].multiselect("Department", unique_clean(df["Department"]) if "Department" in df.columns else [],
                                    key=f"{key_prefix}_dept")
        sel_prio = c[4].multiselect("Priority", unique_clean(df["Priority"]) if "Priority" in df.columns else [],
                                    key=f"{key_prefix}_prio")

        # Date range
        start_col = "Start Date" if "Start Date" in df.columns else None
        end_col = "Finish Date" if "Finish Date" in df.columns else ("End Date" if "End Date" in df.columns else None)
        if start_col and end_col:
            st1, st2, _ = st.columns([2,2,1])
            min_date = pd.to_datetime(df[start_col]).min()
            max_date = pd.to_datetime(df[end_col]).max()
            if pd.notna(min_date) and pd.notna(max_date):
                dr = st1.date_input("Date Range",
                                    value=(min_date.date(), max_date.date()),
                                    key=f"{key_prefix}_dr")
            else:
                dr = None
            overdue_only = st2.checkbox("Overdue only", key=f"{key_prefix}_overdue")
        else:
            dr = None
            overdue_only = False

    out = df.copy()
    if "Status" in out.columns and sel_status:
        out = out[out["Status"].astype(str).str.strip().isin(sel_status)]
    if "Team" in out.columns and sel_team:
        out = out[out["Team"].astype(str).str.strip().isin(sel_team)]
    if "Region" in out.columns and sel_region:
        out = out[out["Region"].astype(str).str.strip().isin(sel_region)]
    if "Department" in out.columns and sel_dept:
        out = out[out["Department"].astype(str).str.strip().isin(sel_dept)]
    if "Priority" in out.columns and sel_prio:
        out = out[out["Priority"].astype(str).str.strip().isin(sel_prio)]

    if start_col and end_col and dr and isinstance(dr, tuple) and len(dr) == 2:
        start, finish = pd.to_datetime(dr[0]), pd.to_datetime(dr[1])
        m1 = (out[start_col] >= start) | out[start_col].isna()
        m2 = (out[end_col] <= finish) | out[end_col].isna()
        out = out[m1 & m2]

    if overdue_only and end_col:
        today = pd.to_datetime("today").normalize()
        out = out[out[end_col] < today]

    return out

# ========= LOAD DATA =========
OVERVIEW_FILE = "LAfrica_Group_Gantt_Chart_2024_2025.xlsx"
MASTER_FILE = "MASTER_SCHEDULE_Final_With_Priority.xlsx"

try:
    df_overview = load_overview(OVERVIEW_FILE)
    df_master = load_master(MASTER_FILE)
    st.success("Data loaded ✓")
except Exception as e:
    st.error(f"Could not load data files. {e}")
    st.stop()

sector_col_overview = pick_sector_column(df_overview)
sector_col_master = pick_sector_column(df_master)

# ========= TABS =========
tabs = st.tabs([
    "📊 Overview",
    "⚡ Energy",
    "⛏️ Mining",
    "🚚 Logistics",
    "🌾 Agribusiness",
    "💻 ICT",
    "🛢️ Petroleum & Gas",
])

# ========= OVERVIEW TAB =========
with tabs[0]:
    st.title("📊 Overview – All Projects")

    # Filters inside the tab (unique key)
    filtered_overall = apply_filters_inline(df_overview, key_prefix="overview")

    # KPIs
    c1, c2, c3, c4 = st.columns(4)
    total = len(filtered_overall)
    completed = len(filtered_overall[filtered_overall.get("Status", pd.Series()).astype(str).str.lower().isin(["complete","completed","done"])])
    inprog = len(filtered_overall[filtered_overall.get("Status", pd.Series()).astype(str).str.lower().eq("in progress")])
    notstart = len(filtered_overall[filtered_overall.get("Status", pd.Series()).astype(str).str.lower().eq("not started")])
    c1.metric("Total Activities", total)
    c2.metric("Completed", completed)
    c3.metric("In Progress", inprog)
    c4.metric("Not Started", notstart)

    # Charts
    st.markdown("### Status Distribution")
    status_pie(filtered_overall)

    st.markdown("### Weekly Starts & Finishes")
    weekly_starts_finishes(filtered_overall)

    st.markdown("### Gantt Timeline (Overview)")
    gantt_chart(filtered_overall, task_col="Task")

    # Download filtered Overview
    dl_bytes = df_to_excel_bytes(filtered_overall, sheet_name="Overview_Filtered")
    st.download_button(
        "⬇️ Download filtered data (Excel)",
        data=dl_bytes,
        file_name=f"lafrica_overview_filtered_{datetime.now().strftime('%Y%m%d_%H%M')}.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        key="dl_overview_filtered"
    )

# ========= SHARED SECTOR RENDERER =========
def render_sector(sector_label: str, pretty_title: str):
    st.header(pretty_title)

    # Slice Overview + Master for this sector
    df_o = filter_by_sector(df_overview, sector_label, sector_col_overview)
    df_m = filter_by_sector(df_master, sector_label, sector_col_master)

    # Filters inside the tab (prefer Master slice for richer fields)
    base_for_filters = df_m if df_m is not None and not df_m.empty else df_o
    filtered = apply_filters_inline(base_for_filters, key_prefix=sector_label.replace(" ", "_").lower())

    # KPIs
    c1, c2, c3, c4 = st.columns(4)
    total = len(filtered)
    completed = len(filtered[filtered.get("Status", pd.Series()).astype(str).str.lower().isin(["complete","completed","done"])])
    inprog = len(filtered[filtered.get("Status", pd.Series()).astype(str).str.lower().eq("in progress")])
    notstart = len(filtered[filtered.get("Status", pd.Series()).astype(str).str.lower().eq("not started")])
    c1.metric("Activities", total)
    c2.metric("Completed", completed)
    c3.metric("In Progress", inprog)
    c4.metric("Not Started", notstart)

    # Charts
    st.markdown("### Status Distribution")
    status_pie(filtered)

    st.markdown("### Weekly Starts & Finishes")
    weekly_starts_finishes(filtered)

    st.markdown("### Sector Timeline (Gantt)")
    gantt_source = df_o if df_o is not None and not df_o.empty else filtered
    gantt_chart(gantt_source, task_col="Task")

    st.markdown("### Grouped View")
    options = [c for c in ["Team","Region","Department"] if c in filtered.columns]
    if options:
        gcol = st.selectbox(
            "Group by",
            options,
            index=0,
            key=f"groupby_{sector_label.replace(' ','_').lower()}"
        )
        group_bar(filtered, by=gcol, title_prefix="Tasks by ")
    else:
        st.info("No Team/Region/Department columns to group.")

    st.markdown("### Burndown (Planned vs Actual)")
    burndown_from_master(df_m)

    st.markdown("---")
    progress_list(filtered)

    st.markdown("### Detailed Table")
    st.dataframe(filtered, use_container_width=True)

    # Download filtered sector view
    dl_bytes = df_to_excel_bytes(filtered, sheet_name=f"{sector_label}_Filtered")
    st.download_button(
        "⬇️ Download filtered data (Excel)",
        data=dl_bytes,
        file_name=f"lafrica_{sector_label.replace(' ','_').lower()}_filtered_{datetime.now().strftime('%Y%m%d_%H%M')}.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        key=f"dl_{sector_label.replace(' ','_').lower()}_filtered"
    )

# ========= SECTOR TABS =========
with tabs[1]: render_sector("Energy", "⚡ Energy")
with tabs[2]: render_sector("Mining", "⛏️ Mining")
with tabs[3]: render_sector("Logistics", "🚚 Logistics")
with tabs[4]: render_sector("Agribusiness", "🌾 Agribusiness")
with tabs[5]: render_sector("ICT", "💻 ICT")
with tabs[6]: render_sector("Petroleum and Gas", "🛢️ Petroleum & Gas")

# ========= FOOTER =========
st.caption(f"🕒 Last updated: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
