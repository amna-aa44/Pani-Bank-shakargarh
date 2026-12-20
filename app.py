from pathlib import Path
import zipfile, textwrap, json, os

root = Path("/mnt/data/pani_bank_streamlit")
(root / ".streamlit").mkdir(parents=True, exist_ok=True)

files = {}

files["app.py"] = r'''
import os
from datetime import date, timedelta
import requests
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from dotenv import load_dotenv

load_dotenv()

st.set_page_config(page_title="Pani Bank | Shakargarh", page_icon="💧", layout="wide")

st.markdown("""
<style>
.stApp {background: linear-gradient(135deg,#f5fbff 0%,#e8f5ff 48%,#ffffff 100%);}
[data-testid="stSidebar"] {background: linear-gradient(180deg,#dcefff 0%,#f7fbff 100%);}
.hero {padding:1.4rem 1.6rem;border-radius:22px;background:linear-gradient(110deg,#0878bd,#55b9e8 65%,#dff5ff);color:white;margin-bottom:1rem;}
.hero h1 {color:white;margin:0;font-size:2.2rem;}
.hero p {color:#f1fbff;margin:.35rem 0 0 0;}
.metric-card {background:rgba(255,255,255,.88);padding:1rem;border:1px solid #d7eaf7;border-radius:16px;box-shadow:0 4px 16px rgba(28,104,150,.06);}
.small-note {color:#526879;font-size:.88rem;}
</style>
""", unsafe_allow_html=True)

LAT, LON = 32.263, 75.158  # Shakargarh approximate town-centre coordinates
LOCATION = "Shakargarh, Narowal, Punjab, Pakistan"

st.sidebar.markdown("## 💧 Pani Bank")
st.sidebar.caption("Agricultural Water Intelligence")
page = st.sidebar.radio("Navigate", ["Water Observatory", "Modelling & Analysis", "AI Agricultural Assistant"])
st.sidebar.markdown("---")
st.sidebar.markdown("**Pilot area:** Shakargarh, District Narowal")
st.sidebar.caption("Coordinates are an approximate town-centre point. Select a field location and validate locally before farm-level use.")

@st.cache_data(ttl=6*60*60, show_spinner=False)
def get_nasa_power(start: date, end: date):
    url = "https://power.larc.nasa.gov/api/temporal/daily/point"
    params = {
        "parameters": "T2M,T2M_MAX,T2M_MIN,PRECTOTCORR,RH2M,ALLSKY_SFC_SW_DWN",
        "community": "AG", "longitude": LON, "latitude": LAT,
        "start": start.strftime("%Y%m%d"), "end": end.strftime("%Y%m%d"),
        "format": "JSON"
    }
    r = requests.get(url, params=params, timeout=45)
    r.raise_for_status()
    payload = r.json()
    params_data = payload["properties"]["parameter"]
    df = pd.DataFrame(params_data)
    df.index = pd.to_datetime(df.index, format="%Y%m%d")
    df.index.name = "date"
    df = df.replace(-999, np.nan).sort_index()
    df = df.rename(columns={
        "T2M":"temperature_c", "T2M_MAX":"tmax_c", "T2M_MIN":"tmin_c",
        "PRECTOTCORR":"rain_mm", "RH2M":"humidity_pct",
        "ALLSKY_SFC_SW_DWN":"solar_kwh_m2_day"
    })
    return df

@st.cache_data(ttl=60*60, show_spinner=False)
def get_forecast():
    url = "https://api.open-meteo.com/v1/forecast"
    params = {
        "latitude": LAT, "longitude": LON,
        "daily": "temperature_2m_max,temperature_2m_min,precipitation_sum,et0_fao_evapotranspiration",
        "timezone": "Asia/Karachi", "forecast_days": 7
    }
    r = requests.get(url, params=params, timeout=30)
    r.raise_for_status()
    d = r.json()["daily"]
    return pd.DataFrame({
        "date": pd.to_datetime(d["time"]),
        "tmax_c": d["temperature_2m_max"],
        "tmin_c": d["temperature_2m_min"],
        "rain_mm": d["precipitation_sum"],
        "et0_mm": d["et0_fao_evapotranspiration"]
    })

def water_balance(df):
    out = df.copy()
    if "et0_mm" not in out:
        # Hargreaves-Samani reference ET estimate; radiation term is not required.
        # This is a screening estimate, not a locally calibrated irrigation schedule.
        ra = 15.0
        tmean = (out["tmax_c"] + out["tmin_c"]) / 2
        out["et0_mm"] = 0.0023 * (tmean + 17.8) * np.sqrt(
            np.maximum(out["tmax_c"] - out["tmin_c"], 0)
        ) * ra
    out["net_climate_demand_mm"] = out["et0_mm"] - out["rain_mm"].fillna(0)
    out["cumulative_deficit_mm"] = out["net_climate_demand_mm"].clip(lower=0).cumsum()
    out["water_status"] = np.select(
        [out["net_climate_demand_mm"] <= 0, out["net_climate_demand_mm"] <= 3],
        ["Rain may meet reference demand", "Watch soil moisture"],
        default="Potential water deficit"
    )
    return out

def safe_historical(days=365):
    end = date.today() - timedelta(days=3)
    start = end - timedelta(days=days)
    return get_nasa_power(start, end)

def show_data_note():
    st.caption("Data note: NASA POWER is satellite/reanalysis-derived climate information with a processing delay; it is not a live field sensor. Forecast values are model forecasts from Open-Meteo. Soil moisture is not directly measured in this MVP.")

if page == "Water Observatory":
    st.markdown(f'<div class="hero"><h1>💧 Pani Bank</h1><p>Making satellite and weather data useful for Shakargarh farmers</p></div>', unsafe_allow_html=True)
    st.subheader("Agricultural Water Observatory")
    c1, c2 = st.columns([1,2])
    with c1:
        selected_date = st.date_input("Choose an observation date", value=date.today()-timedelta(days=5), min_value=date(2001,1,1), max_value=date.today())
    with c2:
        st.markdown(f"**Area:** {LOCATION}")
        st.markdown("Explore how rainfall and atmospheric water demand change around your selected date.")
    try:
        with st.spinner("Fetching NASA POWER historical observations..."):
            hist = get_nasa_power(selected_date-timedelta(days=14), selected_date)
        hist = hist.reset_index()
        if hist.empty:
            st.warning("No historical observations were returned for this date range.")
        else:
            chosen = hist[hist["date"].dt.date == selected_date]
            if chosen.empty:
                chosen = hist.tail(1)
            row = chosen.iloc[0]
            m1,m2,m3,m4 = st.columns(4)
            m1.metric("Mean temperature", f"{row.get('temperature_c',np.nan):.1f} °C")
            m2.metric("Rainfall", f"{row.get('rain_mm',np.nan):.1f} mm")
            m3.metric("Relative humidity", f"{row.get('humidity_pct',np.nan):.0f}%")
            m4.metric("Solar energy", f"{row.get('solar_kwh_m2_day',np.nan):.1f} kWh/m²")
            st.markdown("### Date-based weather animation")
            anim_metric = st.selectbox("Animate variable", ["rain_mm","temperature_c","humidity_pct","solar_kwh_m2_day"],
                                       format_func=lambda x: {"rain_mm":"Rainfall (mm)","temperature_c":"Temperature (°C)","humidity_pct":"Humidity (%)","solar_kwh_m2_day":"Solar energy (kWh/m²/day)"}[x])
            labels = {"rain_mm":"Rainfall (mm)","temperature_c":"Temperature (°C)","humidity_pct":"Relative humidity (%)","solar_kwh_m2_day":"Solar energy (kWh/m²/day)"}
            plot_df = hist.dropna(subset=[anim_metric]).copy()
            plot_df["day"] = plot_df["date"].dt.strftime("%d %b %Y")
            fig = px.bar(plot_df, x="day", y=anim_metric, animation_frame="day",
                         range_y=[0, max(float(plot_df[anim_metric].max())*1.2, 1)],
                         labels={anim_metric:labels[anim_metric],"day":"Observation date"},
                         title=f"{labels[anim_metric]} around {selected_date:%d %B %Y}")
            fig.update_layout(template="plotly_white", height=420, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(255,255,255,.7)")
            st.plotly_chart(fig, use_container_width=True)
            st.caption("Use the animation controls below the chart to move through daily observations. The selected date determines the displayed observation window.")
        show_data_note()
    except Exception as e:
        st.error(f"Could not retrieve NASA POWER data: {e}")
        st.info("Check your internet connection and try again. NASA POWER may occasionally be unavailable.")

    st.markdown("### Next 7 days: weather outlook")
    try:
        fc = get_forecast()
        fc["date_label"] = fc["date"].dt.strftime("%a, %d %b")
        fc["net_climate_demand_mm"] = fc["et0_mm"] - fc["rain_mm"].fillna(0)
        fc["status"] = np.where(fc["net_climate_demand_mm"] > 3, "Potential deficit", "Rain may offset demand")
        fig = go.Figure()
        fig.add_trace(go.Bar(x=fc["date_label"], y=fc["rain_mm"], name="Forecast rainfall (mm)"))
        fig.add_trace(go.Scatter(x=fc["date_label"], y=fc["et0_mm"], name="Reference ET₀ (mm)", mode="lines+markers", yaxis="y2"))
        fig.update_layout(template="plotly_white", height=360, yaxis=dict(title="Rainfall (mm)"),
                          yaxis2=dict(title="ET₀ (mm)", overlaying="y", side="right"),
                          legend=dict(orientation="h", y=1.12))
        st.plotly_chart(fig, use_container_width=True)
        st.dataframe(fc[["date_label","tmax_c","tmin_c","rain_mm","et0_mm","net_climate_demand_mm","status"]].rename(columns={
            "date_label":"Date","tmax_c":"Max temp °C","tmin_c":"Min temp °C","rain_mm":"Rain mm",
            "et0_mm":"Reference ET₀ mm","net_climate_demand_mm":"ET₀ minus rain mm","status":"Indicative status"
        }), use_container_width=True, hide_index=True)
    except Exception as e:
        st.warning(f"Seven-day forecast is temporarily unavailable: {e}")

elif page == "Modelling & Analysis":
    st.markdown('<div class="hero"><h1>📊 Modelling & Analysis</h1><p>Understand the water balance, not just the weather</p></div>', unsafe_allow_html=True)
    st.sidebar.markdown("### Local terminology")
    st.sidebar.markdown("""
    - **بارش (Rainfall):** آسمان سے آنے والا پانی۔
    - **درجہ حرارت:** گرمی یا سردی کی شدت۔
    - **ET₀:** موسم کی وجہ سے زمین اور پودوں سے پانی کے اُڑنے کی ممکنہ مقدار۔
    - **پانی کا خسارہ:** جب ممکنہ پانی کی طلب، بارش سے زیادہ ہو۔
    - **مٹی کی نمی:** مٹی میں موجود پانی؛ اس ایپ میں براہِ راست سینسر ریڈنگ نہیں۔
    """)
    st.markdown("### Historical climate model")
    period = st.selectbox("Historical period", ["Last 90 days","Last 1 year","Last 3 years"], index=1)
    n_days = {"Last 90 days":90,"Last 1 year":365,"Last 3 years":1095}[period]
    try:
        with st.spinner("Loading NASA POWER data and calculating water balance..."):
            h = safe_historical(n_days).reset_index()
        h = h.dropna(subset=["tmax_c","tmin_c"])
        model = water_balance(h)
        a,b,c = st.columns(3)
        a.metric("Average daily rainfall", f"{model.rain_mm.mean():.2f} mm")
        b.metric("Estimated mean ET₀", f"{model.et0_mm.mean():.2f} mm/day")
        c.metric("Days with potential deficit", f"{(model.net_climate_demand_mm>0).sum()} / {len(model)}")
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=model.date,y=model.rain_mm,name="Rainfall",fill="tozeroy"))
        fig.add_trace(go.Scatter(x=model.date,y=model.et0_mm,name="Estimated reference ET₀"))
        fig.update_layout(template="plotly_white",height=390,title="Rainfall compared with reference atmospheric water demand")
        st.plotly_chart(fig,use_container_width=True)
        fig2 = px.area(model,x="date",y="cumulative_deficit_mm",title="Accumulated positive climate water deficit (screening indicator)")
        fig2.update_layout(template="plotly_white",height=330,yaxis_title="mm (unadjusted)")
        st.plotly_chart(fig2,use_container_width=True)
        st.download_button("Download model data (CSV)", model.to_csv(index=False).encode("utf-8"),
                           file_name="pani_bank_shakargarh_model.csv", mime="text/csv")
        with st.expander("How should I interpret this model?"):
            st.write("""
            ET₀ is reference evapotranspiration: an estimate of atmospheric demand from a standard reference surface.
            The simple difference ET₀ − rainfall is a climate-balance indicator, not the exact irrigation requirement of a crop.
            Actual crop demand also depends on crop type and growth stage (crop coefficient), soil texture, rooting depth,
            irrigation efficiency, field drainage and measured soil moisture. Validate with field observations before acting.
            """)
        show_data_note()
    except Exception as e:
        st.error(f"Modelling data could not be loaded: {e}")

    st.markdown("### Seven-day predictive outlook")
    st.caption("This is a short-range weather-driven outlook, not a trained long-term machine-learning forecast.")
    try:
        f = get_forecast()
        f = water_balance(f)
        f["date_label"] = f["date"].dt.strftime("%a %d %b")
        f["indicative_need"] = f["net_climate_demand_mm"].clip(lower=0)
        fig = px.bar(f,x="date_label",y="indicative_need",color="indicative_need",
                     labels={"date_label":"Forecast day","indicative_need":"ET₀ minus rainfall (mm)"},
                     title="Indicative daily climate water gap")
        fig.update_layout(template="plotly_white",height=350,showlegend=False)
        st.plotly_chart(fig,use_container_width=True)
        st.dataframe(f[["date_label","tmax_c","tmin_c","rain_mm","et0_mm","indicative_need","water_status"]],use_container_width=True,hide_index=True)
    except Exception as e:
        st.warning(f"Forecast unavailable: {e}")

else:
    st.markdown('<div class="hero"><h1>🤖 AI Agricultural Assistant</h1><p>Ask about rainfall, irrigation, soil and water conservation — in Urdu or English</p></div>', unsafe_allow_html=True)
    st.info("The assistant uses the current seven-day forecast and recent climate indicators as context when available. It is an educational decision-support tool, not a substitute for local agronomic advice.")
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        st.warning("To activate the AI chatbot, add an OPENAI_API_KEY in Streamlit Secrets or your local .env file. The rest of the app works without it.")
    if "chat_history" not in st.session_state:
        st.session_state.chat_history = []
    for msg in st.session_state.chat_history:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
    prompt = st.chat_input("Ask in Urdu or English… / اردو یا انگریزی میں سوال کریں")
    if prompt:
        st.session_state.chat_history.append({"role":"user","content":prompt})
        with st.chat_message("user"):
            st.markdown(prompt)
        context = "Location: Shakargarh, Narowal, Pakistan. Explain simply in the language used by the farmer. Never claim direct soil-moisture measurement. Distinguish forecast from historical observations. Do not give exact irrigation prescriptions without crop, growth stage, soil and field measurements. Explain ET0 as atmospheric water demand."
        try:
            try:
                f = get_forecast()
                context += "\nCurrent seven-day forecast data:\n" + f.to_string(index=False)
            except Exception:
                context += "\nSeven-day forecast currently unavailable."
            try:
                h = safe_historical(30)
                context += "\nRecent NASA POWER climate summary:\n" + h.tail(10).to_string()
            except Exception:
                context += "\nNASA POWER history currently unavailable."
            if not api_key:
                answer = "AI is not configured yet. Add OPENAI_API_KEY in Streamlit Secrets to enable Urdu/English answers. You can still explore the Observatory and Modelling pages."
            else:
                from openai import OpenAI
                client = OpenAI(api_key=api_key)
                messages = [{"role":"system","content":"You are Pani Bank's careful agricultural water explainer for Shakargarh farmers. Use clear Urdu or English matching the question. Be practical, cautious and transparent. Do not invent measurements or guarantee yields. Context:\n"+context}]
                messages += [{"role":m["role"],"content":m["content"]} for m in st.session_state.chat_history[-8:]]
                response = client.chat.completions.create(model="gpt-4o-mini",messages=messages,temperature=0.3)
                answer = response.choices[0].message.content
        except Exception as e:
            answer = f"Sorry, the assistant could not respond right now: {e}"
        st.session_state.chat_history.append({"role":"assistant","content":answer})
        with st.chat_message("assistant"):
            st.markdown(answer)
    if st.button("Clear conversation"):
        st.session_state.chat_history = []
        st.rerun()
'''

files["requirements.txt"] = """streamlit>=1.39
pandas>=2.2
numpy>=1.26
requests>=2.32
plotly>=5.24
python-dotenv>=1.0
openai>=1.50
"""

files[".env.example"] = """# Optional: required only for the Urdu/English AI chatbot
OPENAI_API_KEY=your_api_key_here
"""

files[".gitignore"] = """.env
.streamlit/secrets.toml
__pycache__/
*.pyc
.venv/
.DS_Store
"""

files[".streamlit/config.toml"] = """[theme]
primaryColor = "#0878BD"
backgroundColor = "#F5FBFF"
secondaryBackgroundColor = "#E8F5FF"
textColor = "#12364A"
font = "sans serif"

[server]
headless = true
"""

files["README.md"] = r'''# Pani Bank — Shakargarh Agricultural Water Intelligence

A Streamlit MVP that makes climate and remote-sensing information easier to understand for farmers in Shakargarh, District Narowal.

## Features
- Date-selectable NASA POWER historical climate observations and animated daily chart.
- Seven-day weather outlook from Open-Meteo.
- Historical rainfall vs estimated reference evapotranspiration (ET₀).
- Indicative climate water-gap model.
- Urdu/English AI assistant (requires an OpenAI API key).
- CSV export and local-language explanations.

## Data and scientific limitations
- NASA POWER provides gridded/satellite and model-based climate data, not live measurements from an individual farm. Its daily data can have a processing delay.
- Open-Meteo supplies the seven-day forecast; it is not a NASA forecast product.
- The MVP does **not** directly measure soil moisture. It uses rainfall and reference ET₀ to estimate a climate water-gap indicator.
- ET₀ minus rainfall is not the exact crop irrigation requirement. Crop coefficient, growth stage, soil, rooting depth, irrigation efficiency and field observations are needed for farm-level advice.
- Shakargarh coordinates are an approximate town-centre point. Replace with a field/village point for local analysis.
- Outputs are screening/decision-support information, not engineering certification or an official flood warning.

## Run locally (Windows PowerShell)
1. Install Python 3.10 or newer from https://www.python.org/downloads/. During setup, select **Add Python to PATH**.
2. Open PowerShell in this project folder.
3. Create a virtual environment:
   ```powershell
   py -m venv .venv
   ```
4. Activate it:
   ```powershell
   .\.venv\Scripts\Activate.ps1
   ```
   If PowerShell blocks activation, run `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` and activate again.
5. Install packages:
   ```powershell
   python -m pip install --upgrade pip
   pip install -r requirements.txt
   ```
6. Start the app:
   ```powershell
   streamlit run app.py
   ```
7. Your browser should open at `http://localhost:8501`.

## Enable the AI assistant locally
1. Copy `.env.example` to `.env`.
2. Replace the placeholder with your OpenAI API key.
3. Restart Streamlit.
4. Never upload `.env` or publish your API key to GitHub.

## Publish to GitHub
1. Create a new empty repository on GitHub, for example `pani-bank-shakargarh`.
2. In PowerShell, from this project folder:
   ```powershell
   git init
   git add .
   git commit -m "Initial Pani Bank Streamlit MVP"
   git branch -M main
   git remote add origin https://github.com/YOUR-USERNAME/pani-bank-shakargarh.git
   git push -u origin main
   ```
3. Replace `YOUR-USERNAME` with your GitHub username.

## Deploy with Streamlit Community Cloud
1. Visit https://share.streamlit.io/ and sign in with GitHub.
2. Select **Create app**.
3. Choose your repository, branch `main`, and main file path `app.py`.
4. Open **Advanced settings / Secrets** and add:
   ```toml
   OPENAI_API_KEY = "your-real-api-key"
   ```
   This step is optional for the rest of the app, but required for the chatbot.
5. Click **Deploy**. Streamlit will install packages from `requirements.txt`.
6. Test all three pages on the public app URL.

## Suggested next development stage
For a more complete Pani Bank pilot, add:
- village-specific points and a map;
- SMAP soil-moisture product integration and quality flags;
- SoilGrids texture and infiltration context;
- Sentinel-1 flood extent and Sentinel-2 vegetation/surface-water layers;
- citizen well-depth logging and village water buckets;
- local validation with farmers and a hydrogeologist.

NASA resources: https://power.larc.nasa.gov/ | https://giovanni.gsfc.nasa.gov/ | https://appeears.earthdatacloud.nasa.gov/
Forecast API: https://open-meteo.com/
'''

for name, content in files.items():
    p = root / name
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(textwrap.dedent(content).lstrip(), encoding="utf-8")

zip_path = Path("/mnt/data/pani_bank_shakargarh_streamlit_github.zip")
with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as z:
    for p in root.rglob("*"):
        if p.is_file():
            z.write(p, Path("pani_bank_shakargarh") / p.relative_to(root))

print(f"Created {zip_path}")
print("Project files:")
for p in sorted(root.rglob("*")):
    if p.is_file():
        print("-", p.relative_to(root))
