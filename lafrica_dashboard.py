import streamlit as st
import pandas as pd
from datetime import datetime, timedelta
import base64
from pathlib import Path

# ======================
# PAGE CONFIG
# ======================
st.set_page_config(
    page_title="Lafrica Project Dashboard",
    layout="wide"
)

# ======================
# BACKGROUND (no extra libs)
# ======================
def set_background(image_path: str, overlay_opacity: float = 0.30):
    try:
        img_bytes = Path(image_path).read_bytes()
        encoded = base64.b64encode(img_bytes).decode()
        st.markdown(f"""
        <style>
        [data-testid="stAppViewContainer"] {{
            background: url("data:image/webp;base64,{encoded}") center/cover no-repeat fixed;
            position: relative;
        }}
        [data-testid="stAppViewContainer"]::before {{
            content: "";
            position: fixed;
            inset: 0;
            background: rgba(0,0,0,{overlay_opacity});
            pointer-events: none;
            z-index: 0;
        }}
        [data-testid="stAppViewContainer"] > .main {{
            position: relative;
            z-index: 1;
        }}
        /* Sticky header + cards */
        .sticky-header {{
            position: sticky; top: 0; z-index: 999; background: rgba(0,0,0,0.65);
            backdrop-filter: blur(4px); border-bottom: 1px solid #ffffff22;
            padding: 12px 0;
        }}
        .card {{
            border: 1px solid #ffffff33; border-radius: 16px; padding: 16px;
            background: rgba(255,255,255,0.88); backdrop-filter: blur(2px);
        }}
        .kpi-card {{
            border: 1px solid #ffffff33; border-radius: 16px; padding: 16px;
            background: rgba(0,0,0,0.50); color: #fff;
        }}
        .timeline-row {{
            display:flex; align-items:center; gap:10px; margin-bottom:8px;
        }}
        .timeline-bar {{
            height: 14px; border-radius: 7px; background: linear-gradient(90deg,#22c55e,#3b82f6);
        }}
        .timeline-track {{
            flex:1; height:14px; background:#ffffff55; border-radius:8px; overflow:hidden;
        }}
        .label-dark {{ color:#e5e7eb; }}
        .muted-dark {{ color:#9ca3af; font-size: 12px; }}
        </style>
        """, unsafe_allow_html=True)
    except Exception as e:
        st.warning(f"Background not set: {e}")

set_background("energy.webp", overlay_opacity=0.32)

# ======================
# HEADER
# ======================
st.markdown('<div class="sticky-header">', unsafe_allow_html=True)
h1_col1, h1_col2 = st.columns([1, 6])
with h1_col1:
    st.image("logo new 2.png", width=120)
with h1_col2:
    st.markdown("<h1 class='label-dark' style='margin:0'>Lafrica Project Dashboard</h1>", unsafe_allow_html=True)
    st.markdown("<div class='muted-dark'>Operational overview • Project status • Delivery velocity</div>", unsafe_allow_html=True)
st.markdown('</div>', unsafe_allow_html=True)

# ======================
# DEMO DATA (editable)
# ======================
today = datetime.today().date()
demo = pd.DataFrame({
    "Task": ["Solar Farm A", "Wind Site B", "Hydro Plant C", "Battery Hub D", "Grid Upgrade E"],
    "Team": ["Engineering", "Operations", "Engineering", "Ops", "Engineering"],
    "Region": ["South", "North", "East", "Central", "West"],
    "Status": ["In Progress", "In Progress", "Completed", "Blocked", "Pending"],
    "Start": [today - timedelta(days=28), today - timedelta(days=20), today - timedelta(days=35), today - timedelta(days=7), today + timedelta(days=4)],
    "Finish": [today + timedelta(days=14), today + timedelta(days=10), today - timedelta(days=2), today + timedelta(days=30), today + timedelta(days=20)],
    "Progress": [0.68, 0.52, 1.00, 0.10, 0.00],  # 0..1
    "Priority": ["High", "Medium", "High", "High", "Low"]
})

# ======================
# KPIs
# ======================
total = len(demo)
completed = (demo["Status"].str.lower().isin(["completed", "complete", "done"])).sum()
in_progress = (demo["Status"].str.lower() == "in progress").sum()
blocked = (demo["Status"].str.lower().isin(["blocked", "on hold"])).sum()

k1, k2, k3, k4 = st.columns(4)
with k1: st.metric("Total Activities", total)
with k2: st.metric("Completed", completed)
with k3: st.metric("In Progress", in_progress)
with k4: st.metric("Blocked / On Hold", blocked)

st.markdown("")

# ======================
# ROW 1: Status Distribution + Weekly Throughput + Top Risks
# ======================
c1, c2, c3 = st.columns([1.1, 1.2, 0.9])

with c1:
    st.markdown("#### Status distribution")
    status_counts = demo["Status"].value_counts().sort_index()
    st.bar_chart(status_counts)

with c2:
    st.markdown("#### Weekly throughput (starts vs finishes)")
    # Build weekly counts from dates
    tmp = demo.copy()
    tmp["StartW"] = pd.to_datetime(tmp["Start"]).dt.to_period("W").apply(lambda r: r.start_time).dt.date
    tmp["FinishW"] = pd.to_datetime(tmp["Finish"]).dt.to_period("W").apply(lambda r: r.start_time).dt.date
    starts = tmp.groupby("StartW").size().rename("Starts")
    finishes = tmp.groupby("FinishW").size().rename("Finishes")
    weeks = pd.date_range(today - timedelta(weeks=6), today + timedelta(weeks=4), freq="W-MON").date
    weekly = pd.DataFrame(index=weeks)
    weekly = weekly.join(starts, how="left").join(finishes, how="left").fillna(0).astype(int)
    st.area_chart(weekly)

with c3:
    st.markdown("#### Priority mix")
    pr_counts = demo["Priority"].value_counts().reindex(["High","Medium","Low"], fill_value=0)
    st.bar_chart(pr_counts)

# ======================
# ROW 2: Burndown (Planned vs Actual) + Progress List
# ======================
b1, b2 = st.columns([1.5, 1])

with b1:
    st.markdown("#### Burndown (planned vs actual)")
    # Simple burndown: remaining tasks over days
    plan_df = demo.copy()
    # timeline
    start_min = pd.to_datetime(plan_df["Start"]).min().date()
    finish_max = pd.to_datetime(plan_df["Finish"]).max().date()
    rng = pd.date_range(start_min, finish_max, freq="D").date

    def planned_remaining(day):
        return len(plan_df[plan_df["Finish"].apply(lambda d: d > day)])

    def actual_remaining(day):
        # Treat tasks with Progress == 1 or Status Completed as done
        done_mask = (plan_df["Progress"] >= 0.999) | (plan_df["Status"].str.lower().isin(["completed","complete","done"]))
        done_by_day = (done_mask & (plan_df["Finish"] <= day)).sum()
        return len(plan_df) - done_by_day

    burndown = pd.DataFrame({
        "Planned Remaining": [planned_remaining(d) for d in rng],
        "Actual Remaining": [actual_remaining(d) for d in rng],
    }, index=rng)
    st.line_chart(burndown)

with b2:
    st.markdown("#### Task progress")
    for _, r in demo.iterrows():
        pct = float(r["Progress"])
        st.write(f"**{r['Task']}** – {int(pct*100)}% ({r['Status']})")
        st.progress(min(max(pct, 0.0), 1.0))

# ======================
# ROW 3: Timeline Preview (Gantt-like, no libs)
# ======================
st.markdown("#### Timeline preview")
# Compute normalized positions for each task bar within global range
global_start = pd.to_datetime(demo["Start"]).min()
global_finish = pd.to_datetime(demo["Finish"]).max()
total_days = max(1, (global_finish - global_start).days)

for _, r in demo.iterrows():
    s = pd.to_datetime(r["Start"])
    f = pd.to_datetime(r["Finish"])
    left_pct = max(0, (s - global_start).days / total_days) * 100
    width_pct = max(2, (f - s).days / total_days * 100)  # min width for visibility
    st.markdown(f"""
    <div class="timeline-row">
        <div class="muted-dark" style="min-width:180px">{r['Task']}</div>
        <div class="timeline-track">
            <div class="timeline-bar" style="margin-left:{left_pct}%; width:{width_pct}%;"></div>
        </div>
        <div class="muted-dark" style="min-width:140px; text-align:right">
            {pd.to_datetime(r['Start']).date()} → {pd.to_datetime(r['Finish']).date()}
        </div>
    </div>
    """, unsafe_allow_html=True)

# ======================
# DATA TABLE
# ======================
st.markdown("#### Detailed table")
show = demo.copy()
show["Start"] = pd.to_datetime(show["Start"]).dt.date
show["Finish"] = pd.to_datetime(show["Finish"]).dt.date
st.dataframe(show, use_container_width=True)

# ======================
# FOOTER
# ======================
st.caption(f"Last updated: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
