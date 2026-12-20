import os
from datetime import date, timedelta

from google import genai
from google.genai import types
import pandas as pd
import plotly.express as px
import requests
import streamlit as st

st.set_page_config(
    page_title="Pani Bank | Shakargarh",
    page_icon="💧",
    layout="wide"
)

# ---------------- DESIGN ----------------

st.markdown("""
<style>
.stApp {
    background: linear-gradient(
        135deg, #eaf6ff, #ffffff, #dcefff
    );
}
[data-testid="stSidebar"] {
    background: linear-gradient(
        180deg, #d5edff, #f5fbff
    );
}
.hero {
    background: linear-gradient(110deg, #0866a8, #55b9e8);
    padding: 25px;
    border-radius: 18px;
    color: white;
}
.hero h1 {color:white;}
.hero p {color:white;}
</style>
""", unsafe_allow_html=True)

st.markdown("""
<div class="hero">
<h1>💧 Pani Bank</h1>
<p>Agricultural Water Intelligence for Shakargarh</p>
</div>
""", unsafe_allow_html=True)

# ---------------- LOCATION ----------------

with st.sidebar:
    st.title("Pani Bank")
    st.write("Shakargarh, District Narowal")

    latitude = st.number_input(
        "Latitude", value=32.2667, format="%.4f"
    )
    longitude = st.number_input(
        "Longitude", value=75.1667, format="%.4f"
    )

    selected_date = st.date_input(
        "Select observation date",
        value=date.today() - timedelta(days=5),
        min_value=date(2001, 1, 1),
        max_value=date.today()
    )

    st.divider()
    st.subheader("Local terminology")
    st.markdown("""
    - بارش = Rainfall
    - درجہ حرارت = Temperature
    - مٹی کی نمی = Soil moisture
    - ET₀ = موسمی پانی کی طلب
    - پانی کا خسارہ = Water deficit

    ET₀ describes atmospheric water demand.
    It does not directly measure field soil moisture.
    """)

# ---------------- NASA HISTORICAL DATA ----------------

@st.cache_data(ttl=3600)
def get_nasa_data(lat, lon, start, end):

    url = "https://power.larc.nasa.gov/api/temporal/daily/point"

    params = {
        "parameters": "T2M,T2M_MAX,T2M_MIN,PRECTOTCORR,RH2M,ALLSKY_SFC_SW_DWN",
        "community": "AG",
        "longitude": lon,
        "latitude": lat,
        "start": start.strftime("%Y%m%d"),
        "end": end.strftime("%Y%m%d"),
        "format": "JSON"
    }

    response = requests.get(url, params=params, timeout=45)
    response.raise_for_status()

    data = response.json()["properties"]["parameter"]

    df = pd.DataFrame(data)
    df.index = pd.to_datetime(df.index, format="%Y%m%d")
    df.index.name = "Date"

    return df.replace(-999, float("nan")).reset_index()


# ---------------- SEVEN DAY FORECAST ----------------

@st.cache_data(ttl=1800)
def get_forecast(lat, lon):

    url = "https://api.open-meteo.com/v1/forecast"

    params = {
        "latitude": lat,
        "longitude": lon,
        "daily": (
            "temperature_2m_max,"
            "temperature_2m_min,"
            "precipitation_sum,"
            "et0_fao_evapotranspiration"
        ),
        "forecast_days": 7,
        "timezone": "Asia/Karachi"
    }

    response = requests.get(url, params=params, timeout=30)
    response.raise_for_status()

    data = response.json()["daily"]

    return pd.DataFrame({
        "Date": pd.to_datetime(data["time"]),
        "Maximum temperature": data["temperature_2m_max"],
        "Minimum temperature": data["temperature_2m_min"],
        "Rainfall": data["precipitation_sum"],
        "ET0": data["et0_fao_evapotranspiration"]
    })


# ---------------- THREE PAGES ----------------

dashboard, modelling, chatbot = st.tabs([
    "🌦️ Water Observatory",
    "📊 Modelling",
    "🤖 AI Assistant"
])


# ================ PAGE 1 =================

with dashboard:

    st.header("Agricultural Water Observatory")

    st.write(
        "Explore historical climate observations "
        "for your selected date."
    )

    try:

        start = selected_date - timedelta(days=7)

        historical = get_nasa_data(
            latitude,
            longitude,
            start,
            selected_date
        )

        chosen = historical[
            historical["Date"].dt.date == selected_date
        ]

        if not chosen.empty:

            row = chosen.iloc[0]

            a, b, c, d = st.columns(4)

            a.metric("Temperature", f"{row['T2M']:.1f} °C")
            b.metric("Rainfall", f"{row['PRECTOTCORR']:.1f} mm")
            c.metric("Humidity", f"{row['RH2M']:.1f}%")
            d.metric(
                "Solar radiation",
                f"{row['ALLSKY_SFC_SW_DWN']:.1f}"
            )

        else:
            st.info(
                "No observation available for this date."
            )

        st.subheader("Animated climate observations")

        variable = st.selectbox(
            "Choose a climate variable",
            ["PRECTOTCORR", "T2M", "RH2M",
             "ALLSKY_SFC_SW_DWN"],
            format_func=lambda x: {
                "PRECTOTCORR": "Rainfall (mm)",
                "T2M": "Temperature (°C)",
                "RH2M": "Humidity (%)",
                "ALLSKY_SFC_SW_DWN": "Solar radiation"
            }[x]
        )

        animation_data = historical.dropna(
            subset=[variable]
        ).copy()

        animation_data["Day"] = (
            animation_data["Date"].dt.strftime("%d %b")
        )

        if not animation_data.empty:

            fig = px.bar(
                animation_data,
                x="Day",
                y=variable,
                animation_frame="Day",
                title="Daily climate animation"
            )

            fig.update_layout(
                template="plotly_white",
                height=420
            )

            st.plotly_chart(
                fig,
                use_container_width=True
            )

    except Exception as error:
        st.error(f"Historical data unavailable: {error}")

    st.subheader("Seven-day weather forecast")

    try:

        forecast = get_forecast(latitude, longitude)

        st.dataframe(
            forecast,
            use_container_width=True,
            hide_index=True
        )

        fig = px.bar(
            forecast,
            x="Date",
            y="Rainfall",
            title="Expected rainfall over the next seven days"
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

    except Exception as error:
        st.warning(f"Forecast unavailable: {error}")

    st.caption(
        "Historical data: NASA POWER. "
        "Forecast: Open-Meteo. "
        "These are gridded/modelled data, not live field sensor readings."
    )


# ================ PAGE 2 =================

with modelling:

    st.header("Water Demand Modelling")

    st.write(
        "Compare expected atmospheric water demand "
        "with rainfall."
    )

    st.info(
        "Water gap = Reference ET0 minus rainfall. "
        "This is a climate indicator, not an exact crop irrigation requirement."
    )

    try:

        forecast = get_forecast(latitude, longitude)

        forecast["Water gap (mm)"] = (
            forecast["ET0"] - forecast["Rainfall"]
        ).clip(lower=0)

        st.subheader("Seven-day water demand model")

        st.dataframe(
            forecast,
            use_container_width=True,
            hide_index=True
        )

        fig = px.bar(
            forecast,
            x="Date",
            y=["Rainfall", "ET0", "Water gap (mm)"],
            barmode="group",
            title="Rainfall versus atmospheric water demand"
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

        st.download_button(
            "Download modelling data",
            forecast.to_csv(index=False),
            "pani_bank_forecast.csv",
            "text/csv"
        )

    except Exception as error:
        st.error(f"Modelling unavailable: {error}")

    with st.expander("Understand the science"):

        st.markdown("""
        **ET0:** Reference evapotranspiration.
        It represents atmospheric demand for water.

        **Rainfall:** Water received from precipitation.

        **Water gap:** The positive difference between
        ET0 and rainfall.

        Actual irrigation requirements also depend on
        crop type, crop growth stage, soil properties,
        root depth and irrigation efficiency.

        Soil moisture is not directly measured in this
        prototype.
        """)


# ================ PAGE 3 =================

with chatbot:

    st.header("Pani Bank AI Agricultural Assistant")

    st.write(
        "Ask agricultural questions in Urdu or English."
    )

    api_key = st.secrets.get(
        "GEMINI_API_KEY",
        os.getenv("GEMINI_API_KEY", "")
    )

    if not api_key:

        st.warning(
            "The AI assistant requires a Gemini API key. "
            "The other application pages work without it."
        )

    if "messages" not in st.session_state:
        st.session_state.messages = []

    for message in st.session_state.messages:

        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    question = st.chat_input(
        "Ask in Urdu or English..."
    )

    if question:

        st.session_state.messages.append({
            "role": "user",
            "content": question
        })

        with st.chat_message("user"):
            st.markdown(question)

        if not api_key:

            answer = (
                "AI is not configured yet. "
                "Please add GEMINI_API_KEY in Streamlit Secrets."
            )

        else:

            try:

                client = genai.Client(api_key=api_key)

                # Build live forecast context for Shakargarh so Gemini answers using real app data
                forecast_context = ""
                try:
                    fc = get_forecast(latitude, longitude)
                    forecast_context = (
                        f"\nCurrent 7-day forecast for Lat {latitude}, Lon {longitude}:\n"
                        + fc.to_string(index=False)
                    )
                except Exception:
                    pass

                response = client.models.generate_content(
                    model="gemini-3.5-flash",
                    config=types.GenerateContentConfig(
                        system_instruction=(
                            "You are Pani Bank, an agricultural "
                            "assistant for Shakargarh, District Narowal farmers. "
                            "Respond in the same language as the user, "
                            "Urdu or English. Use simple local terms "
                            "(بارش, درجہ حرارت, مٹی کی نمی, موسمی پانی کی طلب). "
                            "Never claim that this application measures "
                            "actual field soil moisture. Explain uncertainty "
                            "and avoid unsupported irrigation prescriptions."
                            + forecast_context
                        )
                    ),
                    contents=question
                )

                answer = response.text

            except Exception as error:

                answer = f"AI assistant error: {error}"

        st.session_state.messages.append({
            "role": "assistant",
            "content": answer
        })

        with st.chat_message("assistant"):
            st.markdown(answer)
