import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt

# ======================
#   PAGE CONFIGURATION
# ======================
st.set_page_config(
    page_title="Lafrica Energy Dashboard",
    page_icon="🔆",
    layout="wide"
)

# ======================
#   BACKGROUND
# ======================
page_bg = """
<style>
[data-testid="stAppViewContainer"] {
    background-image: url("energy.webp");
    background-size: cover;
    background-position: center;
    background-attachment: fixed;
}
</style>
"""
st.markdown(page_bg, unsafe_allow_html=True)

# ======================
#   HEADER WITH LOGO
# ======================
col1, col2 = st.columns([1, 6])

with col1:
    st.image("logo new 2.png", width=120)  # 👈 your new logo file

with col2:
    st.markdown(
        "<h1 style='color:white; font-size:40px;'>Lafrica Energy Dashboard</h1>",
        unsafe_allow_html=True
    )
    st.markdown(
        "<h3 style='color:#39FF14;'>Powering Africa with Clean Energy</h3>",
        unsafe_allow_html=True
    )

st.markdown("---")

# ======================
#   SAMPLE DATA
# ======================
data = {
    "Task": ["Solar Installations", "Wind Projects", "Hydro Plants", "Battery Storage"],
    "Progress": [70, 45, 60, 30],
    "Status": ["In Progress", "In Progress", "Completed", "Pending"]
}
df = pd.DataFrame(data)

# ======================
#   PROGRESS BARS
# ======================
st.subheader("Project Progress")
for i, row in df.iterrows():
    st.write(f"**{row['Task']}** ({row['Status']})")
    st.progress(row["Progress"] / 100)

# ======================
#   PIE CHART (Statuses)
# ======================
st.subheader("Project Status Overview")
status_counts = df["Status"].value_counts()

fig1, ax1 = plt.subplots()
ax1.pie(status_counts, labels=status_counts.index, autopct="%1.1f%%", startangle=90)
ax1.axis("equal")
st.pyplot(fig1)

# ======================
#   WEEKLY LINE CHART
# ======================
st.subheader("Weekly Progress")
weekly_data = pd.DataFrame({
    "Week": ["W1", "W2", "W3", "W4"],
    "Planned": [20, 40, 60, 80],
    "Actual": [15, 35, 55, 70]
})

fig2, ax2 = plt.subplots()
ax2.plot(weekly_data["Week"], weekly_data["Planned"], marker="o", label="Planned")
ax2.plot(weekly_data["Week"], weekly_data["Actual"], marker="o", label="Actual")
ax2.set_ylabel("Progress (%)")
ax2.set_title("Planned vs Actual")
ax2.legend()
st.pyplot(fig2)
