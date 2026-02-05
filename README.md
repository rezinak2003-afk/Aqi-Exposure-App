This project is a real-world Air Quality Exposure Monitoring System designed for people who are most affected by air pollution such as asthma patients, children, elderly, and heart patients.
It helps users track daily exposure, understand health risk, and plan safer travel days.

Problem Statement:

Air pollution is a silent health threat in Indian cities. Most people do not understand how daily AQI exposure affects breathing issues, children’s health, and heart-related risks. Existing AQI apps show numbers but do not provide actionable, personalized guidance or travel planning support.

Project Objectives:

1. To track daily AQI exposure and convert it into a simple health risk score
2. To help sensitive users (asthma, elderly, children) make safer daily decisions
3. To provide a symptom tracker and analyze AQI-symptom correlation using data science
4. To generate a city-wise pollution heatmap dashboard
5. To predict safer travel days using next-week AQI forecasting

Key Features:

1. Live Exposure Monitoring

Displays current AQI of selected city (dataset-based)
AQI category (Good / Moderate / Poor etc.)
Daily Exposure Score & Health Risk %
Safe Time Window recommendation
Mask recommendation and health precautions

2. Health Monitoring Module

Symptom tracker (breathlessness, cough, wheezing, sinus issues etc.)
Emergency precautions if AQI is high + symptoms severe
Weekly symptom trend chart
AQI vs symptom correlation analysis (Data Science insight)

3. City Heatmap + Travel Planner:

Heatmap dashboard of all cities with pollution zones (color-coded)
Top 3 safest & top 3 most polluted cities
Next 7 days AQI prediction for travel planning
Suggests safest day to travel

Dataset Used:
Dataset: city_day.csv
(Contains daily AQI data for multiple Indian cities (2015–2020))

Tech Stack:
1. Python
2. Streamlit (UI + deployment)
3. Pandas, NumPy (data analysis)
4. Matplotlib (visualization)
5. Basic forecasting using trend regression

How to Run the Project:

1. Install required libraries:
pip install -r requirements.txt

2. Run Streamlit app:
streamlit run app.py

3. Open the local URL shown in terminal (example):
http://localhost:8501

4. Output Files Generated:
exposure_history.csv → stores daily exposure scores
symptom_log.csv → stores symptom tracker entries

Disclaimer:
This project provides awareness and preventive guidance only.
It is not medical advice. For serious symptoms, consult a doctor.