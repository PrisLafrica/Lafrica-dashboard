# LAFRICA Dashboard (Energy Gantt enriched with Master hover details)
import streamlit as st 
import pandas as pd
import plotly.express as px
from datetime import datetime, timedelta
from io import BytesIO
import base64
from pathlib import Path
import numpy as np

# ========== PAGE CONFIG ==========
st.set_page_config(layout="wide", page_title="LAFRICA Dashboard")

# ========== FULL-PAGE BACKGROUND ==========
def set_background(image_path: str, opacity: float = 0.32):
    try:
        img_bytes = Path(image_path).read_bytes()
        encoded = base64.b64encode(img_bytes).decode()
        st.markdown(f"""
        <style>
        [data-testid="stAppViewContainer"] {{
            background: url("data:image;base64,{encoded}") center/cover no-repeat fixed;
            position: relative;
        }}
        [data-testid="stAppViewContainer"]::before {{
            content: "";
            position: fixed; inset: 0;
            background: rgba(0,0,0,{opacity});
            pointer-events: none; z-index: 0;
        }}
        [data-testid="stAppViewContainer"] > .main {{ position: relative; z-index: 1; }}

        html, body, [data-testid="stAppViewContainer"] .main {{ font-size: 20px; }}
        h1 {{ font-size: 2.8rem !important; }}
        h2 {{ font-size: 2.1rem !important; }}
        h3 {{ font-size: 1.5rem !important; }}

        div[role="tablist"] button p {{ font-size: 1.25rem !important; font-weight: 700; }}
        div[role="tablist"] button {{ padding: 12px 20px !important; }}

        [data-testid="stMetricLabel"] {{ font-size: 1.15rem !important; }}
        [data-testid="stMetricValue"] {{ font-size: 2.6rem !important; }}

        .sticky-header {{ position: sticky; top: 0; z-index: 999; background: transparent; padding: 8px 0 6px; }}
        .brand-wrap {{ width: 100%; display: flex; justify-content: center; }}
        .brand-banner {{
          width: min(98vw, 1600px);
          height: clamp(110px, 16vw, 220px);
          border-radius: 16px; overflow: hidden;
          box-shadow: 0 10px 28px rgba(0,0,0,0.28);
          background: rgba(0,0,0,0.18);
          display:flex; align-items:center; justify-content:center; padding: 6px 12px;
        }}
        .brand-banner img {{ max-height: 100%; max-width: 100%; width: auto; height: auto; object-fit: contain; }}

        /* "Glass" containers so charts/tables pop on the bg */
        div[data-testid="stPlotlyChart"] {{
          background: rgba(17,24,39,0.30); backdrop-filter: blur(6px); -webkit-backdrop-filter: blur(6px);
          border-radius: 16px; padding: 12px; box-shadow: 0 6px 18px rgba(0,0,0,0.25); border: 1px solid rgba(255,255,255,0.18);
        }}
        div[data-testid="stDataFrameContainer"] {{
          background: rgba(17,24,39,0.24); backdrop-filter: blur(6px); -webkit-backdrop-filter: blur(6px);
          border-radius: 14px; padding: 6px 6px 2px; box-shadow: 0 6px 18px rgba(0,0,0,0.22); border: 1px solid rgba(255,255,255,0.16);
        }}
        details[data-testid="stExpander"] > summary {{ background: rgba(17,24,39,0.22); backdrop-filter: blur(4px); -webkit-backdrop-filter: blur(4px); border-radius: 12px; }}
        details[data-testid="stExpander"] > div[role="region"] {{ background: rgba(17,24,39,0.18); backdrop-filter: blur(4px); -webkit-backdrop-filter: blur(4px); border-radius: 12px; }}
        </style>
        """, unsafe_allow_html=True)
    except Exception as e:
        st.warning(f"Background image not set. ({e})")

set_background("energy.webp", opacity=0.32)

# ========== HEADER ==========
def brand_banner(image_path: str):
    try:
        img_bytes = Path(image_path).read_bytes()
        encoded = base64.b64encode(img_bytes).decode()
        st.markdown(
            f"""
            <div class="sticky-header">
              <div class="brand-wrap">
                <div class="brand-banner">
                  <img src="data:image/png;base64,{encoded}" alt="LAFRICA Logo"/>
                </div>
              </div>
            </div>
            """,
            unsafe_allow_html=True
        )
    except Exception:
        st.markdown('<div class="sticky-header"><h2 style="margin:0;color:#fff">LAFRICA</h2></div>', unsafe_allow_html=True)

brand_banner("logo new 2.png")

# ========== FILES ==========
OVERVIEW_FILE = "LAfrica_Group_Gantt_Chart_2024_2025.xlsx"
MASTER_FILE   = "MASTER_SCHEDULE_Final_With_Priority.xlsx"  # keep your current name

# ========== HELPERS ==========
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
    if not isinstance(value, str): return 0.0
    v = value.strip().lower()
    if v in {"complete","completed","done"}: return 1.0
    if v in {"in progress","ongoing","active"}: return 0.55
    if v in {"blocked","on hold"}: return 0.25
    return 0.0

@st.cache_data
def load_sheets(path: str) -> dict:
    try:
        return pd.read_excel(path, sheet_name=None)
    except Exception as e:
        st.error(f"Could not open {path}: {e}")
        return {}

@st.cache_data
def load_overview(path: str):
    sheets = load_sheets(path)
    if not sheets:
        return pd.DataFrame()
    df = pd.concat(sheets.values(), ignore_index=True)
    df = coerce_dates(df, ["Start Date","End Date"])
    return df

@st.cache_data
def load_master(path: str):
    # Reads the "Master" sheet; change if your sheet is named differently
    try:
        df = pd.read_excel(path, sheet_name="Master")
    except Exception:
        # fallback: first sheet
        book = pd.read_excel(path, sheet_name=None)
        df = next(iter(book.values())) if book else pd.DataFrame()
    df = coerce_dates(df, ["Start Date","Finish Date","End Date"])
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

def date_range_filter_ui(df, start_col, end_col, key_prefix):
    if start_col not in df.columns: return None
    s_min = pd.to_datetime(df[start_col]).min()
    e_col = end_col if end_col in df.columns else None
    e_max = pd.to_datetime(df[e_col]).max() if e_col else pd.to_datetime(df[start_col]).max()
    if pd.isna(s_min) or pd.isna(e_max): return None
    s1, s2, _ = st.columns([2,2,1])
    return s1.date_input("Date Range", value=(s_min.date(), e_max.date()), key=f"{key_prefix}_date_range")

def apply_filters_inline(df, key_prefix=""):
    if df is None or df.empty: return df
    with st.expander("Filters", expanded=False):
        c = st.columns(5)
        sel_status = c[0].multiselect("Status", unique_clean(df["Status"]) if "Status" in df.columns else [], key=f"{key_prefix}_status")
        sel_team   = c[1].multiselect("Team",   unique_clean(df["Team"])   if "Team" in df.columns else [], key=f"{key_prefix}_team")
        sel_region = c[2].multiselect("Region", unique_clean(df["Region"]) if "Region" in df.columns else [], key=f"{key_prefix}_region")
        sel_dept   = c[3].multiselect("Department", unique_clean(df["Department"]) if "Department" in df.columns else [], key=f"{key_prefix}_dept")
        sel_prio   = c[4].multiselect("Priority", unique_clean(df["Priority"]) if "Priority" in df.columns else [], key=f"{key_prefix}_prio")

        start_col = "Start Date" if "Start Date" in df.columns else None
        end_col   = "Finish Date" if "Finish Date" in df.columns else ("End Date" if "End Date" in df.columns else None)
        dr = date_range_filter_ui(df, start_col, end_col or "End Date", key_prefix) if start_col else None
        overdue_only = c[0].checkbox("Overdue only", key=f"{key_prefix}_overdue")

    out = df.copy()
    if "Status" in out.columns and sel_status: out = out[out["Status"].astype(str).str.strip().isin(sel_status)]
    if "Team"   in out.columns and sel_team:   out = out[out["Team"].astype(str).str.strip().isin(sel_team)]
    if "Region" in out.columns and sel_region: out = out[out["Region"].astype(str).str.strip().isin(sel_region)]
    if "Department" in out.columns and sel_dept: out = out[out["Department"].astype(str).str.strip().isin(sel_dept)]
    if "Priority"   in out.columns and sel_prio: out = out[out["Priority"].astype(str).str.strip().isin(sel_prio)]

    if dr and isinstance(dr, tuple) and len(dr) == 2 and start_col:
        start, finish = pd.to_datetime(dr[0]), pd.to_datetime(dr[1])
        end_col2 = "Finish Date" if "Finish Date" in out.columns else ("End Date" if "End Date" in out.columns else None)
        if end_col2:
            m1 = (out[start_col] >= start) | out[start_col].isna()
            m2 = (out[end_col2] <= finish) | out[end_col2].isna()
            out = out[m1 & m2]

    if overdue_only:
        end_col2 = "Finish Date" if "Finish Date" in out.columns else ("End Date" if "End Date" in out.columns else None)
        if end_col2:
            today = pd.to_datetime("today").normalize()
            out = out[out[end_col2] < today]

    return out

# ---------- Plotly styling helper ----------
def style_fig(fig, title=None):
    fig.update_layout(
        template="plotly_white",
        title=title or fig.layout.title.text,
        title_font=dict(size=26, color="#f1f5f9"),
        font=dict(size=18, color="#f1f5f9"),
        legend=dict(font=dict(size=16, color="#f1f5f9")),
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)'
    )
    return fig

# ========== NEW: Master ↔ Overview merge for Energy Gantt ==========
def _normalize_key(s: pd.Series) -> pd.Series:
    return s.astype(str).str.strip().str.lower()

def _make_task_key(df: pd.DataFrame) -> pd.Series:
    # Prefer Sub Task if present, else Task, else first col
    choice = None
    for c in ["Sub Task","Sub-Task","Subtask","Task","Activity","Item"]:
        if c in df.columns:
            choice = c; break
    if choice is None:
        choice = df.columns[0]
    return _normalize_key(df[choice])

def merge_overview_master_for_sector(df_overview_sector: pd.DataFrame,
                                     df_master_sector: pd.DataFrame) -> pd.DataFrame:
    if df_overview_sector is None: return pd.DataFrame()
    o = df_overview_sector.copy()
    o["__task_key"] = _make_task_key(o)

    if df_master_sector is None or df_master_sector.empty:
        m = pd.DataFrame(columns=["__task_key"])
    else:
        m = df_master_sector.copy()
        m["__task_key"] = _make_task_key(m)

    # Columns we want to bring from master (only if they exist)
    master_cols_priority = [
        "Owner","Team","Department","Region","Status","Priority","Milestone",
        "Progress","Progress %","Percent Complete","Dependencies","Notes","Description"
    ]
    master_date_cols = ["Start Date","Finish Date","End Date"]

    cols_from_master = [c for c in master_cols_priority + master_date_cols if c in m.columns]
    m_small = m[["__task_key"] + cols_from_master] if cols_from_master else m[["__task_key"]]

    merged = o.merge(m_small, on="__task_key", how="left", suffixes=(""," (M)"))

    # Choose dates: prefer Overview's dates; if missing, use Master's
    if "Start Date" not in merged.columns and "Start Date (M)" in merged.columns:
        merged.rename(columns={"Start Date (M)":"Start Date"}, inplace=True)
    else:
        if "Start Date" in merged.columns and "Start Date (M)" in merged.columns:
            merged["Start Date"] = merged["Start Date"].fillna(merged["Start Date (M)"])

    # Final/Finish/End
    end_col = None
    if "End Date" in merged.columns: end_col = "End Date"
    if "Finish Date" in merged.columns: end_col = "Finish Date"
    if end_col is None and "Finish Date (M)" in merged.columns:
        merged["Finish Date"] = merged["Finish Date (M)"]; end_col = "Finish Date"
    if end_col is None and "End Date (M)" in merged.columns:
        merged["End Date"] = merged["End Date (M)"]; end_col = "End Date"

    # Human-readable task label (Sub Task > Task)
    label_col = next((c for c in ["Sub Task","Sub-Task","Subtask","Task","Activity","Item"] if c in merged.columns), None)
    if label_col is None:
        label_col = merged.columns[0]
    merged["__label"] = merged[label_col].astype(str)

    # Build a rich tooltip text from available fields
    def fmt_dt(x):
        try:
            return pd.to_datetime(x).strftime("%Y-%m-%d")
        except Exception:
            return str(x) if pd.notna(x) else "—"

    def row_tooltip(r):
        sdate = fmt_dt(r.get("Start Date"))
        fdate = fmt_dt(r.get("Finish Date") if "Finish Date" in merged.columns else r.get("End Date"))
        pieces = [
            f"<b>{r.get('__label','Task')}</b>",
            f"🗓 {sdate} → {fdate}",
        ]
        for k in ["Status","Priority","Owner","Team","Department","Region","Milestone","Dependencies","Notes","Description"]:
            if k in merged.columns:
                val = r.get(k)
                if pd.notna(val) and str(val).strip() != "":
                    pieces.append(f"<b>{k}:</b> {val}")
        # Progress fields
        if "Progress" in merged.columns and pd.notna(r.get("Progress")):
            pieces.append(f"<b>Progress:</b> {r.get('Progress')}")
        for k in ["Progress %","Percent Complete"]:
            if k in merged.columns and pd.notna(r.get(k)):
                pct = r.get(k)
                try:
                    pct = float(pct)
                    if pct <= 1.5: pct *= 100
                    pct = f"{pct:.0f}%"
                except Exception:
                    pct = str(pct)
                pieces.append(f"<b>Progress:</b> {pct}")
                break
        return "<br>".join(pieces)

    merged["__tooltip"] = merged.apply(row_tooltip, axis=1)
    return merged

def status_pie(df, title="Project Status Breakdown"):
    if df is None or df.empty or "Status" not in df.columns:
        st.info("No status data to chart."); return
    fig = px.pie(df, names="Status", title=title, hole=0.35)
    style_fig(fig)
    st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})

def weekly_starts_finishes(df, title="Weekly Starts & Finishes"):
    if df is None or df.empty or "Start Date" not in df.columns:
        st.info("No dated rows to chart weekly trends."); return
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
    if plot.empty: st.info("No weekly data to display."); return
    fig = px.line(plot, x="StartW", y="Count", color="Type", markers=True, title=title)
    fig.update_traces(marker=dict(size=10), line=dict(width=3))
    style_fig(fig)
    st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})

def gantt_chart_basic(df, start_col="Start Date", end_col=None, task_col="Task", color_col="Priority"):
    if df is None or df.empty: st.info("No data for timeline."); return
    if start_col not in df.columns: st.info(f"Gantt needs '{start_col}'."); return
    end_col = end_col or ("Finish Date" if "Finish Date" in df.columns else ("End Date" if "End Date" in df.columns else None))
    if end_col is None or task_col not in df.columns:
        st.info("Gantt requires Start/Finish (or End) dates and a Task column."); return
    try:
        fig = px.timeline(df, x_start=start_col, x_end=end_col, y=task_col, color=color_col if color_col in df.columns else None)
        fig.update_yaxes(autorange="reversed")
        style_fig(fig, "Timeline")
        st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})
    except Exception as e:
        st.warning(f"Could not render Gantt: {e}")

def gantt_chart_energy_enriched(df_overview_sector, df_master_sector):
    """Energy-only: merged, with custom rich hover from Master + Overview."""
    merged = merge_overview_master_for_sector(df_overview_sector, df_master_sector)
    if merged.empty:
        st.info("No Energy data for timeline."); return

    # Choose end col
    end_col = "Finish Date" if "Finish Date" in merged.columns else ("End Date" if "End Date" in merged.columns else None)
    if end_col is None or "Start Date" not in merged.columns:
        st.info("Energy Gantt requires Start/Finish (or End) dates."); return

    try:
        fig = px.timeline(
            merged,
            x_start="Start Date",
            x_end=end_col,
            y="__label",
            color="Priority" if "Priority" in merged.columns else None,
            title="Energy Timeline (with Master details)"
        )
        fig.update_yaxes(autorange="reversed")
        # Attach our pre-built HTML tooltip
        fig.update_traces(
            customdata=np.stack(merged["__tooltip"].astype(str).values),
            hovertemplate="%{customdata}"
        )
        style_fig(fig)
        st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})
    except Exception as e:
        st.warning(f"Could not render Energy timeline: {e}")

def group_bar(df, by="Team", title_prefix="Tasks by "):
    if df is None or df.empty or by not in df.columns:
        st.info(f"No '{by}' data to group."); return
    dfg = df.groupby([by, "Status"], dropna=False).size().reset_index(name="Count")
    fig = px.bar(dfg, x=by, y="Count", color="Status", barmode="group", title=f"{title_prefix}{by}")
    style_fig(fig)
    st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})

def progress_list(df, limit=12):
    st.markdown("### Task Progress")
    if df is None or df.empty:
        st.info("No tasks to show."); return
    task_col = "Task" if "Task" in df.columns else df.columns[0]
    prog_col = next((c for c in ["Progress","Progress %","Percent Complete","Completion"] if c in df.columns), None)
    sample = df.head(limit) if len(df) > limit else df
    for _, row in sample.iterrows():
        task = str(row.get(task_col, "Task"))
        if prog_col:
            try:
                raw = float(row.get(prog_col)); pct = raw / (100.0 if raw > 1.5 else 1.0)
            except Exception:
                pct = status_progress(row.get("Status"))
        else:
            pct = status_progress(row.get("Status"))
        st.write(f"**{task}**")
        st.progress(min(max(pct, 0.0), 1.0))

def burndown_from_master(df_master_sector, title="Burndown (Planned vs Actual)"):
    if df_master_sector is None or df_master_sector.empty:
        st.info("No master data for burndown."); return
    if "Start Date" not in df_master_sector.columns or "Finish Date" not in df_master_sector.columns:
        st.info("Burndown needs Start Date and Finish Date in Master."); return
    df = df_master_sector.copy()
    start = pd.to_datetime(df["Start Date"]).min()
    end = pd.to_datetime(df["Finish Date"]).max()
    if pd.isna(start) or pd.isna(end):
        st.info("Not enough dates to compute burndown."); return
    days = (end - start).days
    step = 1 if days <= 90 else 3
    timeline = [start + timedelta(days=i) for i in range(0, days + 1, step)]
    total = len(df)
    def planned_remaining(day): return total - (df["Finish Date"] <= day).sum()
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
    fig.update_traces(marker=dict(size=8), line=dict(width=3))
    style_fig(fig)
    st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})

# ========== LOAD DATA ==========
sheets       = load_sheets(OVERVIEW_FILE)
df_overview  = load_overview(OVERVIEW_FILE)
df_master    = load_master(MASTER_FILE)
sector_col_o = pick_sector_column(df_overview)
sector_col_m = pick_sector_column(df_master)

if df_overview.empty:
    st.error("Could not load Overview data.")
    st.stop()

st.success("Data loaded ✓")

# ========== TABS ==========
tabs = st.tabs([
    "📊 Overview",
    "⚡ Energy",
    "⛏️ Mining",
    "🚚 Logistics",
    "🌾 Agribusiness",
    "💻 ICT",
    "🛢️ Petroleum & Gas",
])

# ========== OVERVIEW TAB ==========
with tabs[0]:
    st.title("📊 Overview – All Projects")
    filtered_overall = apply_filters_inline(df_overview, key_prefix="overview")
    c1, c2, c3, c4 = st.columns(4)
    total = len(filtered_overall)
    completed = len(filtered_overall[filtered_overall.get("Status", pd.Series()).astype(str).str.lower().isin(["complete","completed","done"])])
    inprog = len(filtered_overall[filtered_overall.get("Status", pd.Series()).astype(str).str.lower().eq("in progress")])
    notstart = len(filtered_overall[filtered_overall.get("Status", pd.Series()).astype(str).str.lower().eq("not started")])
    c1.metric("Total Activities", total)
    c2.metric("Completed", completed)
    c3.metric("In Progress", inprog)
    c4.metric("Not Started", notstart)

    st.markdown("### Status Distribution")
    status_pie(filtered_overall)

    st.markdown("### Weekly Starts & Finishes")
    weekly_starts_finishes(filtered_overall)

    st.markdown("### Gantt Timeline (Overview)")
    gantt_chart_basic(filtered_overall, task_col="Task")

    dl_bytes = df_to_excel_bytes(filtered_overall, sheet_name="Overview_Filtered")
    st.download_button(
        "⬇️ Download filtered data (Excel)",
        data=dl_bytes,
        file_name=f"lafrica_overview_filtered_{datetime.now().strftime('%Y%m%d_%H%M')}.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        key="dl_overview_filtered"
    )

# ========== SHARED SECTOR RENDERER ==========
def render_sector(sector_label: str, pretty_title: str, energy_mode=False):
    st.header(pretty_title)

    df_o = filter_by_sector(df_overview, sector_label, sector_col_o)
    df_m = filter_by_sector(df_master, sector_label, sector_col_m)

    base_for_filters = df_m if not df_m.empty else df_o
    filtered = apply_filters_inline(base_for_filters, key_prefix=sector_label.replace(" ", "_").lower())

    c1, c2, c3, c4 = st.columns(4)
    total = len(filtered)
    completed = len(filtered[filtered.get("Status", pd.Series()).astype(str).str.lower().isin(["complete","completed","done"])])
    inprog = len(filtered[filtered.get("Status", pd.Series()).astype(str).str.lower().eq("in progress")])
    notstart = len(filtered[filtered.get("Status", pd.Series()).astype(str).str.lower().eq("not started")])
    c1.metric("Activities", total)
    c2.metric("Completed", completed)
    c3.metric("In Progress", inprog)
    c4.metric("Not Started", notstart)

    st.markdown("### Status Distribution")
    status_pie(filtered)

    st.markdown("### Weekly Starts & Finishes")
    weekly_starts_finishes(filtered)

    st.markdown("### Sector Timeline (Gantt)")
    if energy_mode:
        # Energy timeline enriched with Master details + rich hover
        gantt_chart_energy_enriched(df_o, df_m)
    else:
        # Other sectors keep the basic Gantt
        gantt_source = df_o if not df_o.empty else filtered
        gantt_chart_basic(gantt_source, task_col="Task")

    st.markdown("### Grouped View")
    options = [c for c in ["Team","Region","Department"] if c in filtered.columns]
    if options:
        gcol = st.selectbox("Group by", options, index=0, key=f"groupby_{sector_label.replace(' ','_').lower()}")
        group_bar(filtered, by=gcol, title_prefix="Tasks by ")
    else:
        st.info("No Team/Region/Department columns to group.")

    st.markdown("### Burndown (Planned vs Actual)")
    burndown_from_master(df_m)

    st.markdown("---")
    progress_list(filtered)

    st.markdown("### Detailed Table")
    st.dataframe(filtered, use_container_width=True)

    dl_bytes = df_to_excel_bytes(filtered, sheet_name=f"{sector_label}_Filtered")
    st.download_button(
        "⬇️ Download filtered data (Excel)",
        data=dl_bytes,
        file_name=f"lafrica_{sector_label.replace(' ','_').lower()}_filtered_{datetime.now().strftime('%Y%m%d_%H%M')}.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        key=f"dl_{sector_label.replace(' ','_').lower()}_filtered"
    )

# ========== SECTOR TABS ==========
with tabs[1]: render_sector("Energy", "⚡ Energy", energy_mode=True)
with tabs[2]: render_sector("Mining", "⛏️ Mining")
with tabs[3]: render_sector("Logistics", "🚚 Logistics")
with tabs[4]: render_sector("Agribusiness", "🌾 Agribusiness")
with tabs[5]: render_sector("ICT", "💻 ICT")
with tabs[6]: render_sector("Petroleum and Gas", "🛢️ Petroleum & Gas")

# ========== FOOTER ==========
st.caption(f"🕒 Last updated: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
