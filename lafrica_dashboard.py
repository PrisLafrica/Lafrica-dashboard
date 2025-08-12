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
    return sorted(pd.unique(series.dropna().astype(str).str.strip()))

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

# ========= ONE GLOBAL SIDEBAR FILTER (applies to ALL tabs) =========
def build_global_filter_options(df_o: pd.DataFrame, df_m: pd.DataFrame):
    def u(col):
        vals = []
        if col in df_o.columns: vals.append(df_o[col])
        if col in df_m.columns: vals.append(df_m[col])
        if not vals: return []
        return unique_clean(pd.concat(vals, ignore_index=True))
    opts = {
        "Status": u("Status"),
        "Team": u("Team"),
        "Region": u("Region"),
        "Department": u("Department"),
        "Priority": u("Priority"),
    }
    # Date bounds
    start_min = pd.Series([], dtype="datetime64[ns]")
    if "Start Date" in df_o.columns: start_min = pd.concat([start_min, df_o["Start Date"]])
    if "Start Date" in df_m.columns: start_min = pd.concat([start_min, df_m["Start Date"]])
    start_min = pd.to_datetime(start_min, errors="coerce").min()
    end_max = pd.Series([], dtype="datetime64[ns]")
    if "End Date" in df_o.columns: end_max = pd.concat([end_max, df_o["End Date"]])
    if "Finish Date" in df_m.columns: end_max = pd.concat([end_max, df_m["Finish Date"]])
    end_max = pd.to_datetime(end_max, errors="coerce").max()
    return opts, start_min, end_max

def render_global_filters(df_o: pd.DataFrame, df_m: pd.DataFrame):
    opts, start_min, end_max = build_global_filter_options(df_o, df_m)
    with st.sidebar:
        st.markdown("### 🔎 Global Filters (apply to all tabs)")
        sel_status = st.multiselect("Status", opts["Status"], key="global_status")
        sel_team = st.multiselect("Team", opts["Team"], key="global_team")
        sel_region = st.multiselect("Region", opts["Region"], key="global_region")
        sel_dept = st.multiselect("Department", opts["Department"], key="global_dept")
        sel_prio = st.multiselect("Priority", opts["Priority"], key="global_prio")

        if pd.notna(start_min) and pd.notna(end_max):
            dr = st.date_input("Date Range", value=(start_min.date(), end_max.date()), key="global_daterange")
        else:
            dr = None
        overdue_only = st.checkbox("Overdue only", key="global_overdue")

        # Download: all data after global filters (combined)
        st.markdown("---")
        st.caption("Download the globally filtered dataset")
    return {
        "status": sel_status,
        "team": sel_team,
        "region": sel_region,
        "dept": sel_dept,
        "prio": sel_prio,
        "daterange": dr,
        "overdue": overdue_only,
    }

def apply_global_filters(df: pd.DataFrame, sel: dict):
    if df is None or df.empty:
        return df
    out = df.copy()
    if "Status" in out.columns and sel["status"]:
        out = out[out["Status"].astype(str).str.strip().isin(sel["status"])]
    if "Team" in out.columns and sel["team"]:
        out = out[out["Team"].astype(str).str.strip().isin(sel["team"])]
    if "Region" in out.columns and sel["region"]:
        out = out[out["Region"].astype(str).str.strip().isin(sel["region"])]
    if "Department" in out.columns and sel["dept"]:
        out = out[out["Department"].astype(str).str.strip().isin(sel["dept"])]
    if "Priority" in out.columns and sel["prio"]:
        out = out[out["Priority"].astype(str).str.strip().isin(sel["prio"])]

    dr = sel["daterange"]
    if dr and isinstance(dr, tuple) and len(dr) == 2:
        start, finish = pd.to_datetime(dr[0]), pd.to_datetime(dr[1])
        start_col = "Start Date" if "Start Date" in out.columns else None
        end_col = "Finish Date" if "Finish Date" in out.columns else ("End Date" if "End Date" in out.columns else None)
        if start_col and end_col:
            m1 = (out[start_col] >= start) | out[start_col].isna()
            m2 = (out[end_col] <= finish) | out[end_col].isna()
            out = out[m1 & m2]

    if sel["overdue"]:
        end_col = "Finish Date" if "Finish Date" in out.columns else ("End Date" if "End Date" in out.columns else None)
        if end_col:
            today = pd.to_datetime("today").normalize()
            out = out[out[end_col] < today]
    return out

# Render once, apply everywhere
_global_sel = render_global_filters(df_overview, df_master)
filtered_overview_global = apply_global_filters(df_overview, _global_sel)
filtered_master_global = apply_global_filters(df_master, _global_sel)

# Global download (combined)
with st.sidebar:
    try:
        combined = pd.concat([filtered_overview_global.assign(_source="Overview"),
                              filtered_master_global.assign(_source="Master")], ignore_index=True)
    except Exception:
        combined = filtered_overview_global.copy()
    bytes_all = df_to_excel_bytes(combined, sheet_name="Filtered_All")
    st.download_button(
        "⬇️ Download filtered (ALL tabs)",
        data=bytes_all,
        file_name=f"lafrica_filtered_all_{datetime.now().strftime('%Y%m%d_%H%M')}.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        key="dl_all_filtered"
    )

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
    dfO = filtered_overview_global

    c1, c2, c3, c4 = st.columns(4)
    total = len(dfO)
    completed = len(dfO[dfO.get("Status", pd.Series()).astype(str).str.lower().isin(["complete","completed","done"])])
    inprog = len(dfO[dfO.get("Status", pd.Series()).astype(str).str.lower().eq("in progress")])
    notstart = len(dfO[dfO.get("Status", pd.Series()).astype(str).str.lower().eq("not started")])
    c1.metric("Total Activities", total)
    c2.metric("Completed", completed)
    c3.metric("In Progress", inprog)
    c4.metric("Not Started", notstart)

    st.markdown("### Status Distribution")
    status_pie(dfO)

    st.markdown("### Weekly Starts & Finishes")
    weekly_starts_finishes(dfO)

    st.markdown("### Gantt Timeline (Overview)")
    gantt_chart(dfO, task_col="Task")

    # Download (Overview after global filters)
    dl_bytes = df_to_excel_bytes(dfO, sheet_name="Overview_Filtered")
    st.download_button(
        "⬇️ Download Overview (filtered)",
        data=dl_bytes,
        file_name=f"lafrica_overview_filtered_{datetime.now().strftime('%Y%m%d_%H%M')}.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        key="dl_overview_filtered"
    )

# ========= SHARED SECTOR RENDERER =========
def render_sector(sector_label: str, pretty_title: str):
    st.header(pretty_title)

    df_o = filter_by_sector(filtered_overview_global, sector_label, sector_col_overview)
    df_m = filter_by_sector(filtered_master_global, sector_label, sector_col_master)

    # KPIs use Master slice if available, else Overview slice
    base = df_m if df_m is not None and not df_m.empty else df_o
    c1, c2, c3, c4 = st.columns(4)
    total = len(base)
    completed = len(base[base.get("Status", pd.Series()).astype(str).str.lower().isin(["complete","completed","done"])])
    inprog = len(base[base.get("Status", pd.Series()).astype(str).str.lower().eq("in progress")])
    notstart = len(base[base.get("Status", pd.Series()).astype(str).str.lower().eq("not started")])
    c1.metric("Activities", total)
    c2.metric("Completed", completed)
    c3.metric("In Progress", inprog)
    c4.metric("Not Started", notstart)

    st.markdown("### Status Distribution")
    status_pie(base)

    st.markdown("### Weekly Starts & Finishes")
    weekly_starts_finishes(base)

    st.markdown("### Sector Timeline (Gantt)")
    gantt_source = df_o if df_o is not None and not df_o.empty else base
    gantt_chart(gantt_source, task_col="Task")

    st.markdown("### Grouped View")
    options = [c for c in ["Team","Region","Department"] if c in base.columns]
    if options:
        gcol = st.selectbox(
            "Group by",
            options,
            index=0,
            key=f"groupby_{sector_label.replace(' ','_').lower()}"
        )
        group_bar(base, by=gcol, title_prefix="Tasks by ")
    else:
        st.info("No Team/Region/Department columns to group.")

    st.markdown("### Burndown (Planned vs Actual)")
    burndown_from_master(df_m)

    st.markdown("---")
    progress_list(base)

    st.markdown("### Detailed Table")
    st.dataframe(base, use_container_width=True)

    # Download (sector after global filters)
    dl_bytes = df_to_excel_bytes(base, sheet_name=f"{sector_label}_Filtered")
    st.download_button(
        "⬇️ Download (filtered)",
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
