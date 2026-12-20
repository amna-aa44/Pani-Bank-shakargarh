
import os
import json
from datetime import date, timedelta

from google import genai
from google.genai import types
import pandas as pd
import plotly.express as px
import requests
import streamlit as st
import streamlit.components.v1 as components


st.set_page_config(
    page_title="Pani Bank | Shakargarh",
    page_icon="💧",
    layout="wide"
)


# =====================================================
# DESIGN
# =====================================================

st.markdown("""
<style>
.stApp {
    background: linear-gradient(135deg, #eaf6ff, #ffffff, #dcefff);
}
[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #d5edff, #f5fbff);
}
.hero {
    background: linear-gradient(110deg, #0866a8, #55b9e8);
    padding: 25px;
    border-radius: 18px;
    color: white;
    margin-bottom: 20px;
}
.hero h1, .hero p {
    color: white;
}
.info-card {
    background: rgba(255,255,255,0.85);
    border: 1px solid #cce6f7;
    border-radius: 14px;
    padding: 17px;
    height: 100%;
}
.info-card h3 {
    color: #0866a8;
}
.small-note {
    color: #557184;
    font-size: 13px;
}
</style>
""", unsafe_allow_html=True)


st.markdown("""
<div class="hero">
    <h1>💧 Pani Bank</h1>
    <p>Agricultural Water Intelligence for Shakargarh</p>
    <p>Connecting climate information, water-demand modelling
    and agricultural knowledge.</p>
</div>
""", unsafe_allow_html=True)


# =====================================================
# LOCATION AND SIDEBAR
# =====================================================

with st.sidebar:

    st.title("💧 Pani Bank")
    st.write("Shakargarh, District Narowal")

    latitude = st.number_input(
        "Latitude",
        value=32.2667,
        format="%.4f"
    )

    longitude = st.number_input(
        "Longitude",
        value=75.1667,
        format="%.4f"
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
    - نمی = Humidity
    - مٹی کی نمی = Soil moisture
    - ET₀ = موسمی پانی کی طلب
    - پانی کا خسارہ = Water deficit

    **Important:** ET₀ describes atmospheric water
    demand. It does not directly measure the moisture
    present in a farmer's field.
    """)

    st.divider()

    st.caption(
        "Pani Bank uses gridded climate information and "
        "weather forecasts. It is not connected to physical "
        "soil-moisture sensors."
    )


# =====================================================
# NASA HISTORICAL DATA
# =====================================================

@st.cache_data(ttl=3600)
def get_nasa_data(lat, lon, start, end):

    url = "https://power.larc.nasa.gov/api/temporal/daily/point"

    params = {
        "parameters": (
            "T2M,T2M_MAX,T2M_MIN,PRECTOTCORR,"
            "RH2M,ALLSKY_SFC_SW_DWN"
        ),
        "community": "AG",
        "longitude": lon,
        "latitude": lat,
        "start": start.strftime("%Y%m%d"),
        "end": end.strftime("%Y%m%d"),
        "format": "JSON"
    }

    response = requests.get(
        url,
        params=params,
        timeout=45
    )

    response.raise_for_status()

    data = response.json()["properties"]["parameter"]

    df = pd.DataFrame(data)

    df.index = pd.to_datetime(
        df.index,
        format="%Y%m%d"
    )

    df.index.name = "Date"

    df = df.replace(-999, float("nan"))

    return df.reset_index()


# =====================================================
# SEVEN-DAY WEATHER FORECAST
# =====================================================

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

    response = requests.get(
        url,
        params=params,
        timeout=30
    )

    response.raise_for_status()

    data = response.json()["daily"]

    return pd.DataFrame({
        "Date": pd.to_datetime(data["time"]),
        "Maximum temperature": data["temperature_2m_max"],
        "Minimum temperature": data["temperature_2m_min"],
        "Rainfall": data["precipitation_sum"],
        "ET0": data["et0_fao_evapotranspiration"]
    })


# =====================================================
# INDICATIVE AGRICULTURAL CALENDAR
# =====================================================
# This is a general seasonal guide for the Shakargarh
# region. Actual timings vary with crop variety, rainfall,
# irrigation access and local farming decisions.

agricultural_calendar = [
    {
        "month": "January",
        "season": "Rabi season",
        "activity": "Wheat crop growth",
        "detail": "Monitor crop growth and soil-water conditions.",
        "water": "Check rainfall and irrigation requirements.",
        "emoji": "🌱"
    },
    {
        "month": "February",
        "season": "Rabi season",
        "activity": "Wheat crop management",
        "detail": "Continue crop monitoring and field management.",
        "water": "Observe temperature and rainfall conditions.",
        "emoji": "🌾"
    },
    {
        "month": "March",
        "season": "Rabi season",
        "activity": "Wheat maturation",
        "detail": "Monitor crop maturity and changing temperatures.",
        "water": "Avoid assuming that all fields need equal irrigation.",
        "emoji": "🌾"
    },
    {
        "month": "April",
        "season": "Rabi season",
        "activity": "Wheat harvesting",
        "detail": "Harvesting commonly takes place during this period.",
        "water": "Consider dry weather and harvest conditions.",
        "emoji": "🚜"
    },
    {
        "month": "May",
        "season": "Transition period",
        "activity": "Field preparation",
        "detail": "Prepare fields for the coming Kharif season.",
        "water": "Monitor increasing heat and atmospheric demand.",
        "emoji": "☀️"
    },
    {
        "month": "June",
        "season": "Kharif season",
        "activity": "Rice nursery and field preparation",
        "detail": "Rice nursery preparation and field preparation may occur.",
        "water": "Monitor rainfall and water availability.",
        "emoji": "🌱"
    },
    {
        "month": "July",
        "season": "Kharif season",
        "activity": "Rice transplanting",
        "detail": "Rice transplanting is commonly undertaken in this period.",
        "water": "Assess rainfall and irrigation-water availability.",
        "emoji": "🌾"
    },
    {
        "month": "August",
        "season": "Kharif season",
        "activity": "Rice crop growth",
        "detail": "Monitor crop development and field conditions.",
        "water": "Track rainfall and changing water demand.",
        "emoji": "🌿"
    },
    {
        "month": "September",
        "season": "Kharif season",
        "activity": "Rice crop management",
        "detail": "Monitor crop health and prepare for maturity.",
        "water": "Observe rainfall and water availability.",
        "emoji": "🌿"
    },
    {
        "month": "October",
        "season": "Kharif season",
        "activity": "Rice maturation and harvesting",
        "detail": "Harvesting may begin depending on crop variety and planting date.",
        "water": "Consider weather conditions during harvest.",
        "emoji": "🚜"
    },
    {
        "month": "November",
        "season": "Rabi season",
        "activity": "Wheat sowing",
        "detail": "Wheat sowing commonly takes place during this period.",
        "water": "Check soil conditions and water availability.",
        "emoji": "🌱"
    },
    {
        "month": "December",
        "season": "Rabi season",
        "activity": "Wheat establishment",
        "detail": "Monitor establishment and early crop growth.",
        "water": "Use rainfall and field observations to guide irrigation.",
        "emoji": "🌾"
    }
]


# =====================================================
# 20-SECOND SEASONAL ANIMATION
# =====================================================

def show_seasonal_animation():

    month_data = json.dumps(agricultural_calendar)

    html = """
    <html>
    <head>
    <style>

    body {
        margin: 0;
        font-family: Arial, sans-serif;
        background: transparent;
    }

    .animation-box {
        background: linear-gradient(135deg, #e3f4ff, #ffffff);
        border: 1px solid #c9e6f8;
        border-radius: 18px;
        padding: 20px;
        text-align: center;
        color: #174967;
    }

    .month-title {
        font-size: 27px;
        font-weight: bold;
        color: #0878bd;
        margin: 8px;
    }

    .crop-icon {
        font-size: 65px;
        margin: 10px;
    }

    .activity {
        font-size: 22px;
        font-weight: bold;
        margin: 10px;
    }

    .detail {
        font-size: 15px;
        margin: 8px;
    }

    .water {
        background: #d7efff;
        border-radius: 10px;
        padding: 10px;
        margin-top: 12px;
        font-size: 14px;
    }

    .season {
        color: #39718e;
        font-size: 14px;
    }

    .progress-background {
        height: 9px;
        background: #d4e9f7;
        border-radius: 10px;
        margin-top: 20px;
        overflow: hidden;
    }

    .progress-fill {
        height: 9px;
        width: 0%;
        background: #0878bd;
        border-radius: 10px;
    }

    button {
        border: none;
        background: #0878bd;
        color: white;
        padding: 9px 18px;
        border-radius: 20px;
        cursor: pointer;
        margin-top: 14px;
        font-size: 14px;
    }

    button:hover {
        background: #055a91;
    }

    </style>
    </head>

    <body>

    <div class="animation-box">

        <div class="season" id="season"></div>

        <div class="month-title" id="month"></div>

        <div class="crop-icon" id="emoji"></div>

        <div class="activity" id="activity"></div>

        <div class="detail" id="detail"></div>

        <div class="water" id="water"></div>

        <div class="progress-background">
            <div class="progress-fill" id="progress"></div>
        </div>

        <div>
            <button onclick="toggleAnimation()" id="playButton">
                Pause animation
            </button>
            <button onclick="restartAnimation()">
                Restart
            </button>
        </div>

        <p style="font-size:12px;color:#66869a;">
            12 months · 20 seconds · Seasonal agricultural guide
        </p>

    </div>

    <script>

    const months = __MONTH_DATA__;

    let currentIndex = 0;
    let playing = true;
    let timer = null;

    const totalDuration = 20000;
    const interval = totalDuration / months.length;

    function displayMonth() {

        const item = months[currentIndex];

        document.getElementById("month").innerText = item.month;
        document.getElementById("season").innerText = item.season;
        document.getElementById("emoji").innerText = item.emoji;
        document.getElementById("activity").innerText = item.activity;
        document.getElementById("detail").innerText = item.detail;
        document.getElementById("water").innerText = item.water;

        document.getElementById("progress").style.width =
            ((currentIndex + 1) / months.length * 100) + "%";
    }

    function nextMonth() {

        currentIndex = (currentIndex + 1) % months.length;
        displayMonth();

    }

    function startAnimation() {

        clearInterval(timer);

        if (playing) {
            timer = setInterval(nextMonth, interval);
        }

    }

    function toggleAnimation() {

        playing = !playing;

        document.getElementById("playButton").innerText =
            playing ? "Pause animation" : "Play animation";

        startAnimation();

    }

    function restartAnimation() {

        currentIndex = 0;
        displayMonth();

        playing = true;

        document.getElementById("playButton").innerText =
            "Pause animation";

        startAnimation();

    }

    displayMonth();
    startAnimation();

    </script>

    </body>
    </html>
    """

    html = html.replace("__MONTH_DATA__", month_data)

    components.html(
        html,
        height=390,
        scrolling=False
    )


# =====================================================
# FOUR APP SECTIONS
# =====================================================

dashboard, modelling, learning, chatbot = st.tabs([
    "🌦️ Water Observatory",
    "📊 Modelling",
    "🌱 Seasonal Agriculture",
    "🤖 AI Assistant"
])


# =====================================================
# PAGE 1: INTERACTIVE WATER OBSERVATORY
# =====================================================

with dashboard:

    st.header("Agricultural Water Observatory")

    st.write(
        "Explore historical climate information for "
        "your selected location and observation date."
    )

    try:

        start = selected_date - timedelta(days=30)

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

            a.metric(
                "Temperature",
                f"{row['T2M']:.1f} °C"
            )

            b.metric(
                "Rainfall",
                f"{row['PRECTOTCORR']:.1f} mm"
            )

            c.metric(
                "Relative humidity",
                f"{row['RH2M']:.1f}%"
            )

            d.metric(
                "Solar radiation",
                f"{row['ALLSKY_SFC_SW_DWN']:.1f}"
            )

        else:

            st.info(
                "No observation is available for the selected date."
            )

        st.subheader("Interactive historical climate explorer")

        variable = st.selectbox(
            "Choose a climate variable",
            [
                "PRECTOTCORR",
                "T2M",
                "RH2M",
                "ALLSKY_SFC_SW_DWN"
            ],
            format_func=lambda x: {
                "PRECTOTCORR": "Rainfall (mm)",
                "T2M": "Temperature (°C)",
                "RH2M": "Relative humidity (%)",
                "ALLSKY_SFC_SW_DWN": "Solar radiation"
            }[x]
        )

        chart_data = historical.dropna(
            subset=[variable]
        ).copy()

        if not chart_data.empty:

            fig = px.line(
                chart_data,
                x="Date",
                y=variable,
                markers=True,
                title="Historical climate trend"
            )

            fig.update_layout(
                template="plotly_white",
                height=420,
                hovermode="x unified"
            )

            st.plotly_chart(
                fig,
                use_container_width=True
            )

            st.caption(
                "Use the chart to examine changes in the selected "
                "climate variable during the 30-day observation window."
            )

        st.subheader("Historical data table")

        st.dataframe(
            historical,
            use_container_width=True,
            hide_index=True
        )

        st.download_button(
            "Download historical data",
            historical.to_csv(index=False),
            "pani_bank_historical_data.csv",
            "text/csv"
        )

    except Exception as error:

        st.error(
            f"Historical data unavailable: {error}"
        )

    st.divider()

    st.subheader("Seven-day weather forecast")

    try:

        forecast = get_forecast(
            latitude,
            longitude
        )

        f1, f2, f3 = st.columns(3)

        f1.metric(
            "Expected rainfall",
            f"{forecast['Rainfall'].sum():.1f} mm"
        )

        f2.metric(
            "Average maximum temperature",
            f"{forecast['Maximum temperature'].mean():.1f} °C"
        )

        f3.metric(
            "Total reference ET₀",
            f"{forecast['ET0'].sum():.1f} mm"
        )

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

        fig.update_layout(
            template="plotly_white",
            height=350
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

    except Exception as error:

        st.warning(
            f"Forecast unavailable: {error}"
        )

    st.caption(
        "Historical data: NASA POWER. Forecast: Open-Meteo. "
        "These are gridded/modelled data and forecast estimates, "
        "not live field sensor readings."
    )


# =====================================================
# PAGE 2: WATER DEMAND MODELLING
# =====================================================

with modelling:

    st.header("Water Demand Modelling")

    st.write(
        "Modelling helps compare expected atmospheric water "
        "demand with rainfall and explore possible water-stress periods."
    )

    st.info(
        "Water gap = max(ET₀ − rainfall, 0). "
        "This is a climate indicator, not an exact crop irrigation requirement."
    )

    try:

        forecast = get_forecast(
            latitude,
            longitude
        )

        forecast["Water gap (mm)"] = (
            forecast["ET0"] - forecast["Rainfall"]
        ).clip(lower=0)

        st.subheader("Seven-day water-demand model")

        st.dataframe(
            forecast,
            use_container_width=True,
            hide_index=True
        )

        fig = px.bar(
            forecast,
            x="Date",
            y=[
                "Rainfall",
                "ET0",
                "Water gap (mm)"
            ],
            barmode="group",
            title="Rainfall versus atmospheric water demand"
        )

        fig.update_layout(
            template="plotly_white",
            height=420
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

        st.download_button(
            "Download modelling data",
            forecast.to_csv(index=False),
            "pani_bank_forecast_model.csv",
            "text/csv"
        )

        st.subheader("How to interpret the model")

        total_rain = forecast["Rainfall"].sum()
        total_et0 = forecast["ET0"].sum()
        total_gap = forecast["Water gap (mm)"].sum()

        c1, c2, c3 = st.columns(3)

        c1.metric(
            "Forecast rainfall",
            f"{total_rain:.1f} mm"
        )

        c2.metric(
            "Reference ET₀",
            f"{total_et0:.1f} mm"
        )

        c3.metric(
            "Accumulated daily water gap",
            f"{total_gap:.1f} mm"
        )

        st.caption(
            "The accumulated daily water gap is a simple indicator. "
            "It should not be interpreted as the volume of irrigation "
            "water required by a specific crop."
        )

    except Exception as error:

        st.error(
            f"Modelling unavailable: {error}"
        )

    st.divider()

    st.subheader("How modelling is useful")

    col1, col2, col3 = st.columns(3)

    with col1:

        st.markdown("""
        <div class="info-card">
        <h3>🚜 Farmers</h3>

        Modelling can help farmers:

        - Understand rainfall patterns.
        - Monitor atmospheric water demand.
        - Identify periods that may need closer field monitoring.
        - Support irrigation planning alongside field observations.
        </div>
        """, unsafe_allow_html=True)

    with col2:

        st.markdown("""
        <div class="info-card">
        <h3>🎓 Students</h3>

        Modelling can help students:

        - Understand climate variables.
        - Explore relationships between rainfall and ET₀.
        - Learn data visualisation.
        - Understand environmental modelling methods.
        </div>
        """, unsafe_allow_html=True)

    with col3:

        st.markdown("""
        <div class="info-card">
        <h3>🔬 Researchers</h3>

        Modelling can help researchers:

        - Examine historical climate trends.
        - Compare environmental variables.
        - Explore seasonal water-demand patterns.
        - Develop further research hypotheses.
        </div>
        """, unsafe_allow_html=True)

    with st.expander("Understand the science"):

        st.markdown("""
        **ET₀ — Reference evapotranspiration**

        ET₀ estimates the atmospheric demand for water
        from a reference surface under given weather conditions.

        **Rainfall**

        The amount of precipitation received over a period.

        **Water gap**

        The positive difference between reference ET₀ and rainfall.

        **Crop evapotranspiration**

        Crop water demand is commonly estimated using:

        ETc = Kc × ET₀

        Here, Kc is the crop coefficient. It varies with crop
        type and growth stage.

        **Important limitations**

        Actual irrigation requirements also depend on soil
        properties, crop growth stage, root depth, effective
        rainfall, irrigation efficiency and field conditions.

        This prototype does not directly measure soil moisture
        or calculate a validated crop-specific irrigation schedule.
        """)


# =====================================================
# PAGE 3: SEASONAL AGRICULTURAL CALENDAR
# =====================================================

with learning:

    st.header("Seasonal Agricultural Calendar")

    st.write(
        "Explore the general seasonal pattern of agricultural "
        "activities in the Shakargarh region."
    )

    st.info(
        "The animation takes approximately 20 seconds to complete "
        "one cycle. It can be paused or restarted."
    )

    st.subheader("20-second seasonal animation")

    show_seasonal_animation()

    st.divider()

    st.subheader("Explore agricultural activities by month")

    selected_month = st.selectbox(
        "Choose a month",
        [item["month"] for item in agricultural_calendar]
    )

    month_info = next(
        item for item in agricultural_calendar
        if item["month"] == selected_month
    )

    st.markdown(f"""
    ### {month_info['emoji']} {month_info['month']}

    **Season:** {month_info['season']}

    **Agricultural activity:** {month_info['activity']}

    **What to observe:** {month_info['detail']}

    **Water-management consideration:** {month_info['water']}
    """)

    st.divider()

    st.subheader("Annual agricultural calendar")

    calendar_df = pd.DataFrame([
        {
            "Month": item["month"],
            "Season": item["season"],
            "Agricultural activity": item["activity"],
            "Water-management consideration": item["water"]
        }
        for item in agricultural_calendar
    ])

    st.dataframe(
        calendar_df,
        use_container_width=True,
        hide_index=True
    )

    st.caption(
        "This is an indicative regional calendar, not an official "
        "crop advisory. Confirm sowing and harvesting dates with "
        "local agricultural extension guidance and field conditions."
    )


# =====================================================
# PAGE 4: GEMINI AI ASSISTANT
# =====================================================

with chatbot:

    st.header("Pani Bank AI Agricultural Assistant")

    st.write(
        "Ask questions in Urdu or English about climate information, "
        "water-demand modelling and agricultural practices."
    )

    try:

        api_key = st.secrets.get(
            "GEMINI_API_KEY",
            os.getenv("GEMINI_API_KEY", "")
        )

    except Exception:

        api_key = os.getenv(
            "GEMINI_API_KEY",
            ""
        )

    if not api_key:

        st.warning(
            "The AI assistant requires a Gemini API key. "
            "The other application sections work without it."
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
                "The AI assistant is not configured yet. "
                "Please add GEMINI_API_KEY in Streamlit Secrets."
            )

        else:

            try:

                client = genai.Client(
                    api_key=api_key
                )

                forecast_context = ""

                try:

                    fc = get_forecast(
                        latitude,
                        longitude
                    )

                    fc["Water gap (mm)"] = (
                        fc["ET0"] - fc["Rainfall"]
                    ).clip(lower=0)

                    forecast_context = (
                        "\n\nCurrent seven-day forecast for "
                        f"Shakargarh coordinates ({latitude}, {longitude}):\n"
                        + fc.to_string(index=False)
                    )

                except Exception:

                    forecast_context = (
                        "\nThe live forecast is currently unavailable."
                    )

                calendar_context = "\n\nIndicative agricultural calendar:\n"

                for item in agricultural_calendar:

                    calendar_context += (
                        f"{item['month']}: "
                        f"{item['activity']}. "
                        f"{item['water']}\n"
                    )

                system_instruction = (
                    "You are Pani Bank, an agricultural and "
                    "environmental information assistant for "
                    "Shakargarh, District Narowal, Pakistan. "
                    "Respond in the same language as the user, "
                    "Urdu or English. Use simple language and "
                    "local terminology where helpful. "
                    "Explain climate information and modelling "
                    "in a way that farmers, students and researchers "
                    "can understand. "
                    "Never claim that this application measures "
                    "actual field soil moisture. "
                    "Do not present ET0 minus rainfall as an exact "
                    "crop irrigation requirement. "
                    "Explain uncertainty and avoid unsupported "
                    "irrigation prescriptions. "
                    "Treat the agricultural calendar as indicative "
                    "rather than a guaranteed recommendation. "
                    + forecast_context
                    + calendar_context
                )

                response = client.models.generate_content(
                    model="gemini-2.5-flash",
                    config=types.GenerateContentConfig(
                        system_instruction=system_instruction
                    ),
                    contents=question
                )

                answer = (
                    response.text
                    if response.text
                    else "I could not generate an answer. Please try again."
                )

            except Exception as error:

                answer = (
                    f"AI assistant error: {error}"
                )

        st.session_state.messages.append({
            "role": "assistant",
            "content": answer
        })

        with st.chat_message("assistant"):

            st.markdown(answer)


# =====================================================
# FOOTER
# =====================================================

st.divider()

st.caption(
    "Pani Bank | Shakargarh, District Narowal | "
    "NASA POWER historical climate data | "
    "Open-Meteo weather forecast | "
    "Educational and research-support prototype"
)
