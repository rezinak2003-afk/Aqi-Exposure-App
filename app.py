import streamlit as st
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import os
from datetime import datetime, timedelta

# -----------------------------
# Page Config
# -----------------------------
st.set_page_config(page_title="AQI Exposure App", layout="wide")

# -----------------------------
# Load Dataset
# -----------------------------
DATA_PATH = "data/city_day.csv"

@st.cache_data
def load_data():
    df = pd.read_csv(DATA_PATH)
    df["Date"] = pd.to_datetime(df["Date"], errors="coerce")
    df = df.dropna(subset=["Date"])
    return df

df = load_data()

# -----------------------------
# Helper Functions
# -----------------------------
def aqi_status(aqi):
    if aqi <= 50:
        return "Good 🟢"
    elif aqi <= 100:
        return "Satisfactory 🟡"
    elif aqi <= 200:
        return "Moderate 🟠"
    elif aqi <= 300:
        return "Poor 🔴"
    elif aqi <= 400:
        return "Very Poor 🟣"
    else:
        return "Severe ⚫"

def health_risk_percent(aqi, profile="normal"):
    multipliers = {
        "normal": 1.0,
        "asthma": 1.35,
        "allergy": 1.2,
        "elderly": 1.45,
        "heart": 1.55,
        "child": 1.4
    }
    m = multipliers.get(profile, 1.0)
    risk = (aqi / 500) * 100 * m
    return min(100, round(risk, 1))

def safe_time_window(aqi):
    if aqi <= 100:
        return "Safe all day (prefer morning)"
    elif aqi <= 200:
        return "Best time: 6 AM – 9 AM"
    elif aqi <= 300:
        return "Only short outing: 6 AM – 8 AM"
    else:
        return "Avoid outdoor exposure today"

def school_work_safe(aqi, profile):
    if profile in ["child"] and aqi > 150:
        return "NOT SAFE ❌ (Child risk high)"
    if profile in ["asthma", "heart", "elderly"] and aqi > 150:
        return "NOT SAFE ❌ (Sensitive group risk)"
    if aqi <= 100:
        return "SAFE ✅"
    elif aqi <= 150:
        return "CAUTION ⚠ (Limit time)"
    else:
        return "NOT SAFE ❌"

def mask_recommendation(aqi):
    if aqi <= 100:
        return "No mask needed (optional surgical mask)"
    elif aqi <= 200:
        return "Surgical mask ok, N95 recommended"
    elif aqi <= 300:
        return "N95 strongly recommended"
    else:
        return "N95 compulsory + avoid going out"

def health_actions(aqi, profile):
    actions = []

    if aqi > 100:
        actions.append("Hydrate more today (water + warm fluids)")
        actions.append("Avoid outdoor workout")

    if aqi > 150:
        actions.append("Keep windows closed during peak traffic hours")
        actions.append("Wash face and change clothes after returning home")

    if profile == "asthma":
        if aqi > 120:
            actions.append("Carry inhaler while stepping out")
            actions.append("Avoid stairs / exertion today")

    if profile in ["heart", "elderly"]:
        if aqi > 120:
            actions.append("Avoid long walks and stress")
            actions.append("Stay indoors during afternoon peak")

    if profile == "child":
        if aqi > 120:
            actions.append("Avoid outdoor playtime today")
            actions.append("Keep child away from balcony/roadside air")

    if aqi > 250:
        actions.append("Use air purifier if available")
        actions.append("Avoid cooking smoke (use exhaust fan)")

    if len(actions) == 0:
        actions.append("Normal precautions are enough today")

    return actions

def generate_ai_summary(aqi, risk):
    if aqi <= 100:
        return f"Air is relatively safe today. Risk is {risk}%. Normal outdoor activity is okay."
    elif aqi <= 200:
        return f"AQI is moderate. Risk is {risk}%. Limit outdoor time and avoid traffic areas."
    elif aqi <= 300:
        return f"AQI is poor. Risk is {risk}%. Wear N95 mask and avoid long exposure."
    else:
        return f"AQI is very high. Risk is {risk}%. Stay indoors as much as possible."

def reduce_exposure_tips(aqi):
    if aqi <= 100:
        return [
            "Walk away from main roads",
            "Avoid standing at traffic signals",
            "Wash face and hands after returning"
        ]
    elif aqi <= 200:
        return [
            "Wear N95 mask outdoors",
            "Avoid jogging or cycling",
            "Prefer inner roads instead of highways"
        ]
    elif aqi <= 300:
        return [
            "Avoid outdoor exposure unless urgent",
            "Keep kids and elderly indoors",
            "Prefer car/public transport over bike"
        ]
    else:
        return [
            "Stay indoors",
            "Avoid any exertion",
            "Keep windows closed",
            "Use air purifier if available"
        ]

# -----------------------------
# Emergency Precautions Logic
# -----------------------------
def emergency_precautions(aqi, symptom_score, profile):
    if profile in ["asthma", "heart", "elderly", "child"] and aqi > 200 and symptom_score >= 8:
        return True
    if aqi > 300 and symptom_score >= 6:
        return True
    return False

# -----------------------------
# Combined Exposure Score
# -----------------------------
def compute_exposure_score(outdoor_aqi, outdoor_minutes, profile, mask_used):
    baseline_indoor = outdoor_aqi * 0.55

    outdoor_component = outdoor_aqi * (outdoor_minutes / 180)
    indoor_component = baseline_indoor * 0.35

    score = outdoor_component + indoor_component

    if mask_used:
        score *= 0.85

    if profile in ["asthma", "heart", "elderly", "child"]:
        score *= 1.15

    return max(0, min(int(score), 300))

def exposure_score_to_risk(exposure_score):
    risk = (exposure_score / 250) * 100
    return max(0, min(int(risk), 100))

# -----------------------------
# Exposure History Storage
# -----------------------------
HISTORY_FILE = "exposure_history.csv"

def save_daily_exposure(city, aqi, risk, exposure_score):
    today = datetime.now().strftime("%Y-%m-%d")
    new_row = pd.DataFrame([{
        "date": today,
        "city": city,
        "aqi": aqi,
        "risk_percent": risk,
        "exposure_score": exposure_score
    }])

    if os.path.exists(HISTORY_FILE):
        hist = pd.read_csv(HISTORY_FILE)
        hist = hist[~((hist["date"] == today) & (hist["city"] == city))]
        hist = pd.concat([hist, new_row], ignore_index=True)
    else:
        hist = new_row

    hist.to_csv(HISTORY_FILE, index=False)

def load_history():
    if os.path.exists(HISTORY_FILE):
        hist = pd.read_csv(HISTORY_FILE)
        hist["date"] = pd.to_datetime(hist["date"])
        return hist
    return pd.DataFrame(columns=["date", "city", "aqi", "risk_percent", "exposure_score"])

# -----------------------------
# Symptom Log Storage
# -----------------------------
SYMPTOM_FILE = "symptom_log.csv"

def save_symptoms(city, symptom_score, breath, cough, wheeze, sneezing, eye_irritation, chest_tightness):
    today = datetime.now().strftime("%Y-%m-%d")
    new_row = pd.DataFrame([{
        "date": today,
        "city": city,
        "symptom_score": symptom_score,
        "breathlessness": breath,
        "cough": cough,
        "wheezing": wheeze,
        "sneezing": sneezing,
        "eye_irritation": eye_irritation,
        "chest_tightness": chest_tightness
    }])

    if os.path.exists(SYMPTOM_FILE):
        s = pd.read_csv(SYMPTOM_FILE)
        s = s[~((s["date"] == today) & (s["city"] == city))]
        s = pd.concat([s, new_row], ignore_index=True)
    else:
        s = new_row

    s.to_csv(SYMPTOM_FILE, index=False)

def load_symptoms():
    if os.path.exists(SYMPTOM_FILE):
        s = pd.read_csv(SYMPTOM_FILE)
        s["date"] = pd.to_datetime(s["date"])
        return s
    return pd.DataFrame(columns=["date", "city", "symptom_score"])

# -----------------------------
# Sidebar Navigation
# -----------------------------
st.sidebar.title("🌍 AQI Exposure App")

mode = st.sidebar.radio(
    "Select Feature",
    ["🌤 Live Exposure", "🩺 Health Monitoring", "🗺 City Heatmap + Travel Planner"]
)


st.sidebar.markdown("---")

city_list = sorted(df["City"].dropna().unique())
selected_city = st.sidebar.selectbox("Select City", city_list)

st.sidebar.markdown("---")
st.sidebar.subheader("🩺 Health Profile")

profile = st.sidebar.selectbox(
    "Select Health Category",
    ["normal", "asthma", "allergy", "elderly", "heart", "child"]
)

outdoor_minutes = st.sidebar.slider("Outdoor time today (minutes)", 0, 180, 45)
mask_used = st.sidebar.checkbox("Mask used outdoors", value=True)

# Weekly Exposure Dashboard
st.sidebar.markdown("---")
st.sidebar.subheader("📊 Weekly Exposure Dashboard")

history_df = load_history()

if not history_df.empty:
    city_hist = history_df[history_df["city"] == selected_city].sort_values("date")
    last_7 = city_hist[city_hist["date"] >= (datetime.now() - timedelta(days=7))]

    if not last_7.empty:
        fig, ax = plt.subplots(figsize=(4.5, 2))
        ax.plot(last_7["date"], last_7["exposure_score"], marker="o")
        ax.set_title("Weekly Exposure Score")
        ax.set_ylabel("Exposure Score")
        ax.set_xlabel("Date")
        plt.xticks(rotation=45)
        st.sidebar.pyplot(fig)
    else:
        st.sidebar.info("No last 7 days exposure data available yet.")
else:
    st.sidebar.info("No exposure history saved yet.")

# -----------------------------
# Main AQI Calculation
# -----------------------------
city_data = df[df["City"] == selected_city].sort_values("Date")
latest_row = city_data.iloc[-1]
latest_aqi = latest_row["AQI"]

if pd.isna(latest_aqi):
    st.error("Latest AQI not available for this city.")
    st.stop()

latest_aqi = float(latest_aqi)
status = aqi_status(latest_aqi)
risk = health_risk_percent(latest_aqi, profile)
safe_window = safe_time_window(latest_aqi)

# =====================================================
# MODE 1: LIVE EXPOSURE
# =====================================================
if mode == "🌤 Live Exposure":
    st.title("🌤 Live AQI Exposure + Health Monitoring")

    exposure_score = compute_exposure_score(latest_aqi, outdoor_minutes, profile, mask_used)
    exposure_risk_percent = exposure_score_to_risk(exposure_score)

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("📍 City", selected_city)
    col2.metric("🌫 Current AQI", int(latest_aqi))
    col3.metric("⚠ Status", status)
    col4.metric("🧠 Exposure Score", exposure_score)

    st.markdown("---")

    st.subheader("🏫 School / Work Safety Indicator")
    st.info(school_work_safe(latest_aqi, profile))

    st.subheader("😷 Mask Recommendation")
    st.warning(mask_recommendation(latest_aqi))

    st.subheader("📌 AI Health Summary")
    st.success(generate_ai_summary(latest_aqi, risk))

    st.subheader("📊 Daily Health Risk %")
    st.metric("Estimated Health Risk", f"{risk}%")
    st.progress(exposure_risk_percent)

    st.subheader("⏰ Safe Time Window")
    st.info(safe_window)

    st.subheader("💡 What You Should Do Today (Based on Your Profile)")
    actions = health_actions(latest_aqi, profile)

    st.markdown(
        f"""
        <div style="background-color:#111827; padding:15px; border-radius:12px;">
        <h4 style="color:white;">Health Actions</h4>
        <ul style="color:white;">
        {''.join([f"<li>{a}</li>" for a in actions])}
        </ul>
        </div>
        """,
        unsafe_allow_html=True
    )

    st.markdown("---")

    st.subheader("📍 Reduce Exposure (Today)")
    tips = reduce_exposure_tips(latest_aqi)

    st.markdown(
        f"""
        <div style="background-color:#1f2937; padding:15px; border-radius:12px;">
        <h4 style="color:white;">Today’s Exposure Reduction Checklist</h4>
        <ul style="color:white;">
        {''.join([f"<li>{t}</li>" for t in tips])}
        </ul>
        </div>
        """,
        unsafe_allow_html=True
    )

    st.markdown("---")

    st.subheader("📈 AQI Trend (Last 30 Days)")
    last_30 = city_data.tail(30)

    fig, ax = plt.subplots(figsize=(8, 3))
    ax.plot(last_30["Date"], last_30["AQI"], marker="o")
    ax.set_title("AQI Trend")
    ax.set_xlabel("Date")
    ax.set_ylabel("AQI")
    plt.xticks(rotation=45)
    st.pyplot(fig)

    save_daily_exposure(selected_city, latest_aqi, risk, exposure_score)
    st.caption(f"Last updated: {latest_row['Date'].strftime('%d %b %Y')} (Dataset-based)")


# =====================================================
# MODE 2: HEALTH MONITORING
# =====================================================
if mode == "🩺 Health Monitoring":
    st.title("🩺 Health Monitoring (Symptoms + Emergency Alerts)")

    st.warning("⚠ Disclaimer: This is not medical advice. Consult a doctor for serious symptoms.")

    baseline_indoor = int(latest_aqi * 0.55)

    st.info(f"Outdoor AQI: **{int(latest_aqi)}** ({status})")
    st.info(f"Estimated Indoor AQI (based on outdoor): **{baseline_indoor}**")

    st.markdown("---")
    st.subheader("📌 Symptom Tracker (Today)")

    breath = st.slider("Breathlessness", 0, 10, 0)
    cough = st.slider("Cough", 0, 10, 0)
    wheeze = st.slider("Wheezing", 0, 10, 0)
    sneezing = st.slider("Sneezing / Sinus irritation", 0, 10, 0)
    eye_irritation = st.slider("Eye irritation", 0, 10, 0)
    chest_tightness = st.slider("Chest tightness", 0, 10, 0)

    symptom_score = breath + cough + wheeze + sneezing + eye_irritation + chest_tightness

    st.metric("Total Symptom Score", symptom_score)

    st.markdown("---")
    st.subheader("📌 Combined Exposure Health Score")

    combined_exposure_score = compute_exposure_score(latest_aqi, outdoor_minutes, profile, mask_used)
    combined_risk = exposure_score_to_risk(combined_exposure_score)

    st.metric("Combined Exposure Score", combined_exposure_score)
    st.progress(combined_risk)

    st.markdown("---")
    st.subheader("📌 Emergency Precaution Check")

    if emergency_precautions(latest_aqi, symptom_score, profile):
        st.error("🚨 Emergency Precaution Alert")
        st.markdown("""
        **Safe Actions (Not medical advice):**
        - Stay indoors as much as possible  
        - Avoid exertion (stairs / running)  
        - Wear N95 mask if stepping out  
        - Carry inhaler/medication (asthma patients)  
        - Hydrate (water + warm fluids)  
        - If breathlessness increases → consult doctor immediately  
        """)
    else:
        st.success("✅ No emergency alert triggered today.")

    if st.button("💾 Save Symptoms for Today"):
        save_symptoms(selected_city, symptom_score, breath, cough, wheeze, sneezing, eye_irritation, chest_tightness)
        st.success("Symptoms saved successfully!")

    st.markdown("---")
    st.subheader("📊 Weekly Symptoms vs AQI Trend")

    symptom_df = load_symptoms()
    city_symptom = symptom_df[symptom_df["city"] == selected_city].sort_values("date")
    last_7_symptom = city_symptom[city_symptom["date"] >= (datetime.now() - timedelta(days=7))]

    if last_7_symptom.empty:
        st.info("No symptom data saved yet for last 7 days.")
    else:
        fig, ax = plt.subplots(figsize=(8, 3))
        ax.plot(last_7_symptom["date"], last_7_symptom["symptom_score"], marker="o")
        ax.set_title("Weekly Symptom Score Trend")
        ax.set_ylabel("Symptom Score")
        ax.set_xlabel("Date")
        plt.xticks(rotation=45)
        st.pyplot(fig)

    st.markdown("---")
    st.subheader("📈 AQI vs Symptom Correlation (Data Science Insight)")

    if not city_symptom.empty:
        merged = pd.merge(
            city_symptom,
            city_data[["Date", "AQI"]],
            left_on="date",
            right_on="Date",
            how="inner"
        )

        if len(merged) >= 5:
            corr = merged["AQI"].corr(merged["symptom_score"])
            st.metric("Correlation (AQI vs Symptoms)", round(corr, 3))

            fig, ax = plt.subplots(figsize=(6, 4))
            ax.scatter(merged["AQI"], merged["symptom_score"])
            ax.set_xlabel("AQI")
            ax.set_ylabel("Symptom Score")
            ax.set_title("AQI vs Symptoms Scatter Plot")
            st.pyplot(fig)

            if corr > 0.5:
                st.error("Strong evidence: Higher AQI is strongly linked to worse symptoms.")
            elif corr > 0.2:
                st.warning("Moderate link: AQI seems to affect your symptoms.")
            else:
                st.success("Weak link: Symptoms not strongly correlated with AQI yet.")
        else:
            st.info("Need at least 5 saved symptom entries to calculate correlation.")
    else:
        st.info("Save symptom data for a few days to generate correlation insights.")

# =====================================================
# MODE 3: CITY HEATMAP + TRAVEL PLANNER
# =====================================================
if mode == "🗺 City Heatmap + Travel Planner":
    st.title("🗺 City Heatmap + Travel Planner (Next 7 Days)")

    st.subheader("🌍 Live City AQI Heatmap (Latest Available Data)")

    # Get latest AQI for each city
    latest_city_aqi = (
        df.sort_values("Date")
        .groupby("City")
        .tail(1)[["City", "AQI", "Date"]]
        .dropna()
        .sort_values("AQI")
    )

    # Function for color coding
    def zone_color(aqi):
        if aqi <= 50:
            return "#2ecc71"  # green
        elif aqi <= 100:
            return "#f1c40f"  # yellow
        elif aqi <= 200:
            return "#e67e22"  # orange
        elif aqi <= 300:
            return "#e74c3c"  # red
        elif aqi <= 400:
            return "#8e44ad"  # purple
        else:
            return "#2c3e50"  # dark

    # Display heatmap as colored cards
    cols = st.columns(4)
    for idx, row in enumerate(latest_city_aqi.itertuples()):
        city = row.City
        aqi_val = int(row.AQI)
        date_val = row.Date.strftime("%d %b %Y")
        status_val = aqi_status(aqi_val)
        color_val = zone_color(aqi_val)

        with cols[idx % 4]:
            st.markdown(
                f"""
                <div style="background-color:{color_val}; padding:15px; border-radius:12px; margin-bottom:10px;">
                    <h4 style="color:white; margin:0;">{city}</h4>
                    <h2 style="color:white; margin:0;">AQI {aqi_val}</h2>
                    <p style="color:white; margin:0;">{status_val}</p>
                    <p style="color:white; font-size:12px; margin:0;">Updated: {date_val}</p>
                </div>
                """,
                unsafe_allow_html=True
            )

    st.markdown("---")

    # Top 3 safest and worst
    st.subheader("🏆 Best & Worst Cities Today")

    safest = latest_city_aqi.head(3)
    worst = latest_city_aqi.tail(3).sort_values("AQI", ascending=False)

    colA, colB = st.columns(2)

    with colA:
        st.success("✅ Top 3 Safest Cities")
        for r in safest.itertuples():
            st.write(f"🌿 **{r.City}** → AQI {int(r.AQI)} ({aqi_status(int(r.AQI))})")

    with colB:
        st.error("🚨 Top 3 Most Polluted Cities")
        for r in worst.itertuples():
            st.write(f"🔥 **{r.City}** → AQI {int(r.AQI)} ({aqi_status(int(r.AQI))})")

    st.markdown("---")

    st.subheader("📅 Next Week Travel Safety Prediction")

    travel_city = st.selectbox("Select city to predict next 7 days AQI", city_list, key="travel_city")

    travel_data = df[df["City"] == travel_city].sort_values("Date").dropna(subset=["AQI"])

    if len(travel_data) < 20:
        st.warning("Not enough historical data for strong prediction.")
    else:
        # Use last 30 days for prediction
        last_30 = travel_data.tail(30).copy()
        last_30["day_index"] = np.arange(len(last_30))

        # Linear trend fit
        x = last_30["day_index"].values
        y = last_30["AQI"].values

        slope, intercept = np.polyfit(x, y, 1)

        future_days = np.arange(len(last_30), len(last_30) + 7)
        predicted_aqi = intercept + slope * future_days
        predicted_aqi = np.clip(predicted_aqi, 10, 500)

        future_dates = [last_30["Date"].max() + timedelta(days=i) for i in range(1, 8)]

        pred_df = pd.DataFrame({
            "Date": future_dates,
            "Predicted AQI": predicted_aqi.astype(int)
        })

        # Best day to travel
        best_day = pred_df.loc[pred_df["Predicted AQI"].idxmin()]

        st.success(
            f"✅ Best Day to Travel: **{best_day['Date'].strftime('%A, %d %b')}** "
            f"(Predicted AQI: {int(best_day['Predicted AQI'])})"
        )

        st.markdown("### 📊 Predicted AQI Trend (Next 7 Days)")

        fig, ax = plt.subplots(figsize=(8, 3))
        ax.plot(pred_df["Date"], pred_df["Predicted AQI"], marker="o")
        ax.set_title(f"Next 7 Days AQI Prediction - {travel_city}")
        ax.set_ylabel("Predicted AQI")
        ax.set_xlabel("Date")
        plt.xticks(rotation=45)
        st.pyplot(fig)

        st.markdown("### 📌 Day-wise Travel Safety Table")
        pred_df["Status"] = pred_df["Predicted AQI"].apply(lambda x: aqi_status(x))
        st.dataframe(pred_df, use_container_width=True)

        st.markdown("---")

        st.subheader("🧠 Travel Recommendation (Explainable Insight)")

        avg_next_week = pred_df["Predicted AQI"].mean()

        if avg_next_week <= 100:
            st.success("Next week looks safe overall. You can plan travel normally.")
        elif avg_next_week <= 200:
            st.warning("Next week AQI is moderate. Prefer the lowest AQI day and avoid heavy outdoor activity.")
        elif avg_next_week <= 300:
            st.error("Next week air quality may be poor. Travel only if needed, wear N95.")
        else:
            st.error("Severe air pollution expected. Avoid travel unless emergency.")


