
import os
import json
import html
from datetime import date, datetime, timedelta

import pandas as pd
import plotly.express as px
import requests
import streamlit as st
import streamlit.components.v1 as components

# Optional Gemini integration
try:
    from google import genai
    from google.genai import types
    GEMINI_AVAILABLE = True
except ImportError:
    GEMINI_AVAILABLE = False


# ============================================================
# 1. PAGE CONFIGURATION
# ============================================================

st.set_page_config(
    page_title="Pani Bank | Agricultural Water Intelligence",
    page_icon="💧",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ============================================================
# 2. BILINGUAL TRANSLATIONS
# ============================================================

TRANSLATIONS = {
    "English": {
        "app_title": "Pani Bank",
        "tagline": "Agricultural Water Intelligence for Smarter Farming",
        "language": "App language / ایپ کی زبان",
        "location": "Location settings",
        "latitude": "Latitude",
        "longitude": "Longitude",
        "date": "Select date",
        "navigation": "Navigation",
        "observatory": "Water Observatory",
        "modelling": "Water Modelling",
        "calendar": "Seasonal Agriculture",
        "assistant": "AI Agriculture Assistant",
        "historical": "Historical Climate Data",
        "forecast": "7-Day Weather Forecast",
        "temperature": "Average Temperature",
        "rainfall": "Rainfall",
        "humidity": "Relative Humidity",
        "solar": "Solar Radiation",
        "max_temp": "Maximum Temperature",
        "min_temp": "Minimum Temperature",
        "water_gap": "Indicative Water Gap",
        "evapotranspiration": "Reference Evapotranspiration",
        "model_title": "Agricultural Water Demand Modelling",
        "model_intro": "This model compares forecast rainfall with reference evapotranspiration to estimate a simple atmospheric water-demand indicator.",
        "farmers": "For Farmers",
        "students": "For Students",
        "researchers": "For Researchers",
        "farmer_text": "Use weather information to plan field inspections, irrigation timing and water conservation.",
        "student_text": "Explore climate variables, rainfall patterns and the relationship between rainfall and atmospheric water demand.",
        "researcher_text": "Use historical and forecast climate information as a starting point for further geospatial and environmental analysis.",
        "science": "Understanding the science",
        "science_text": "Reference evapotranspiration (ET₀) represents the atmospheric demand for water from a reference surface. Crop water demand is commonly estimated using ETc = Kc × ET₀, where Kc is a crop coefficient. Actual irrigation needs also depend on crop stage, effective rainfall, soil properties, root depth and irrigation efficiency.",
        "rainfall_analysis": "40-Year Rainfall Analysis",
        "rainfall_intro": "Explore long-term rainfall patterns, including monsoon and winter rainfall. The analysis uses NASA POWER daily precipitation data where available.",
        "annual_rainfall": "Annual rainfall",
        "seasonal_rainfall": "Average seasonal rainfall",
        "monsoon": "Monsoon (June–September)",
        "winter": "Winter (December–February)",
        "other": "Other months",
        "retention_title": "Guide for Water Retention for Land",
        "retention_intro": "Use these practices to improve soil water conservation. Select practices according to your soil type, crop, drainage and local agricultural advice.",
        "mulching": "Mulching",
        "mulching_text": "Use suitable crop residues or organic mulch to reduce direct soil evaporation and protect the soil surface.",
        "compost": "Mature compost",
        "compost_text": "Add well-decomposed organic matter where appropriate to support soil structure and water-holding capacity.",
        "residue": "Crop residue management",
        "residue_text": "Where practical, retain suitable crop residues instead of burning them. Avoid practices that introduce pests or disease.",
        "cover": "Cover crops",
        "cover_text": "Consider suitable cover crops to protect bare soil, reduce erosion and support soil structure.",
        "harvesting": "Rainwater harvesting",
        "harvesting_text": "Explore safe farm-level rainwater collection and storage, with overflow and drainage provisions.",
        "contour": "Contour and drainage management",
        "contour_text": "Use appropriate contour practices to reduce runoff and erosion. Maintain drainage so intense monsoon rainfall does not cause waterlogging.",
        "soil_warning": "Important: rainfall data alone cannot establish how much water your soil retains. Soil texture, organic matter, infiltration rate and field capacity should be assessed through field observations or soil testing.",
        "animation_title": "Agricultural Calendar for Shakargarh",
        "animation_intro": "A seasonal guide to common agricultural activities. The animation cycles through all 12 months in approximately 20 seconds.",
        "pause": "Pause",
        "restart": "Restart",
        "select_month": "Select a month",
        "annual_calendar": "Annual Agricultural Calendar",
        "activity": "Suggested activity",
        "water_advice": "Water management",
        "season": "Season",
        "chat_title": "Ask Your AI Agriculture Assistant",
        "chat_intro": "Ask questions in English or Urdu about rainfall, irrigation, crops, soil conservation and agricultural practices.",
        "chat_placeholder": "Write your question here...",
        "send": "Send",
        "clear_chat": "Clear conversation",
        "api_missing": "Gemini API key is not configured. Add GEMINI_API_KEY to Streamlit Secrets to enable the chatbot.",
        "api_error": "The AI assistant could not respond. Check your API key, model availability and internet connection.",
        "chat_disclaimer": "AI responses are informational. Confirm important crop, irrigation and soil-management decisions with local agricultural experts.",
        "summary": "Page Summary",
        "summary_observatory": "This page presents historical climate observations and a short-term weather forecast for the selected location.",
        "summary_modelling": "The model compares reference evapotranspiration and forecast rainfall. The water gap is an indicative planning measure, not a crop-specific irrigation prescription.",
        "summary_calendar": "The calendar provides an indicative seasonal guide. Actual planting and field operations should follow local weather, crop variety and agricultural extension advice.",
        "summary_assistant": "The assistant provides general agricultural information. Verify important recommendations with reliable local sources.",
        "download": "Download data as CSV",
        "loading": "Retrieving data...",
        "no_data": "No data is currently available for this selection.",
        "data_note": "Data note",
        "data_note_text": "NASA POWER provides gridded satellite and model-based climate information. It is not a field sensor. Open-Meteo provides forecast estimates. Local conditions may differ.",
        "historical_chart": "Recent Historical Climate",
        "forecast_chart": "Forecast Rainfall and ET₀",
        "rainfall_trend": "Long-term Rainfall by Year",
        "season_chart": "Seasonal Rainfall Distribution",
        "rain_mm": "Rainfall (mm)",
        "et_mm": "ET₀ (mm)",
        "year": "Year",
        "month": "Month",
        "day": "Date",
        "no_forecast": "Forecast data is currently unavailable.",
        "water_gap_note": "Water gap = max(ET₀ − rainfall, 0). This simplified indicator does not account for crop coefficients, effective rainfall, soil moisture or irrigation efficiency.",
        "forecast_caution": "Do not automatically irrigate or stop irrigation based only on this forecast. Check actual field conditions and crop requirements.",
        "start": "Start",
        "end": "End",
        "data_coverage": "Available data coverage",
        "season_note": "Seasonal categories are approximate and intended for local exploration, not official planting instructions.",
        "footer": "Pani Bank | Climate information for informed agricultural decisions"
    },
    "اردو": {
        "app_title": "پانی بینک",
        "tagline": "بہتر زرعی فیصلوں کے لیے پانی اور موسم کی معلومات",
        "language": "ایپ کی زبان / App language",
        "location": "مقام کی معلومات",
        "latitude": "عرض بلد",
        "longitude": "طول بلد",
        "date": "تاریخ منتخب کریں",
        "navigation": "صفحہ منتخب کریں",
        "observatory": "پانی اور موسم کا جائزہ",
        "modelling": "پانی کی ماڈلنگ",
        "calendar": "موسمی زرعی کیلنڈر",
        "assistant": "مصنوعی ذہانت زرعی معاون",
        "historical": "گزشتہ موسمی معلومات",
        "forecast": "اگلے 7 دن کا موسمی اندازہ",
        "temperature": "اوسط درجہ حرارت",
        "rainfall": "بارش",
        "humidity": "ہوا میں نمی",
        "solar": "شمسی شعاعیں",
        "max_temp": "زیادہ سے زیادہ درجہ حرارت",
        "min_temp": "کم سے کم درجہ حرارت",
        "water_gap": "پانی کی ممکنہ کمی",
        "evapotranspiration": "حوالہ جاتی تبخیر و تعرق",
        "model_title": "زرعی پانی کی ضرورت کی ماڈلنگ",
        "model_intro": "یہ ماڈل بارش اور حوالہ جاتی تبخیر و تعرق کا موازنہ کرکے فضا میں پانی کی ممکنہ طلب کا ایک سادہ اندازہ پیش کرتا ہے۔",
        "farmers": "کسانوں کے لیے",
        "students": "طلبہ کے لیے",
        "researchers": "محققین کے لیے",
        "farmer_text": "موسمی معلومات کی مدد سے کھیت کا معائنہ، آبپاشی کی منصوبہ بندی اور پانی کے تحفظ کے فیصلے بہتر بنائیں۔",
        "student_text": "موسمی متغیرات، بارش کے رجحانات اور پانی کی فضائی طلب کے تعلق کو سمجھیں۔",
        "researcher_text": "تاریخی اور متوقع موسمی معلومات کو مزید جغرافیائی اور ماحولیاتی تحقیق کے لیے ابتدائی بنیاد کے طور پر استعمال کریں۔",
        "science": "سائنسی وضاحت",
        "science_text": "حوالہ جاتی تبخیر و تعرق (ET₀) فضا کی جانب سے پانی کی طلب کو ظاہر کرتا ہے۔ فصل کی پانی کی ضرورت کا اندازہ عموماً ETc = Kc × ET₀ سے لگایا جاتا ہے، جہاں Kc فصل کا ضریب ہے۔ اصل آبپاشی کی ضرورت فصل کے مرحلے، مؤثر بارش، مٹی، جڑوں کی گہرائی اور آبپاشی کی کارکردگی پر بھی منحصر ہوتی ہے۔",
        "rainfall_analysis": "گزشتہ 40 سال کی بارش کا تجزیہ",
        "rainfall_intro": "بارش کے طویل مدتی رجحانات، بشمول مون سون اور سردیوں کی بارش، کا جائزہ لیں۔ یہ تجزیہ دستیاب NASA POWER روزانہ بارش کے اعداد و شمار استعمال کرتا ہے۔",
        "annual_rainfall": "سالانہ بارش",
        "seasonal_rainfall": "موسم کے لحاظ سے اوسط بارش",
        "monsoon": "مون سون (جون تا ستمبر)",
        "winter": "سردیاں (دسمبر تا فروری)",
        "other": "دیگر مہینے",
        "retention_title": "زمین میں پانی برقرار رکھنے کے طریقے",
        "retention_intro": "مٹی میں پانی محفوظ رکھنے کے لیے درج ذیل طریقوں پر غور کریں۔ انتخاب مٹی، فصل، نکاسی اور مقامی زرعی مشورے کے مطابق کریں۔",
        "mulching": "ملچنگ",
        "mulching_text": "مناسب فصل کی باقیات یا نامیاتی ملچ استعمال کریں تاکہ مٹی سے پانی کا ضیاع کم ہو اور سطح محفوظ رہے۔",
        "compost": "پختہ کمپوسٹ",
        "compost_text": "ضرورت کے مطابق مکمل تیار شدہ نامیاتی مادہ شامل کریں تاکہ مٹی کی ساخت اور پانی محفوظ رکھنے کی صلاحیت بہتر ہو۔",
        "residue": "فصل کی باقیات کا انتظام",
        "residue_text": "جہاں ممکن ہو مناسب فصل کی باقیات جلانے کے بجائے محفوظ رکھیں۔ کیڑوں اور بیماریوں کے خطرات کا خیال رکھیں۔",
        "cover": "کور کراپس",
        "cover_text": "مناسب کور کراپس پر غور کریں تاکہ خالی زمین محفوظ رہے، کٹاؤ کم ہو اور مٹی کی ساخت بہتر ہو۔",
        "harvesting": "بارش کے پانی کو جمع کرنا",
        "harvesting_text": "کھیت کی سطح پر بارش کا پانی محفوظ کرنے کے محفوظ طریقے اپنائیں اور اضافی پانی کی نکاسی کا انتظام رکھیں۔",
        "contour": "ڈھلوان اور نکاسی کا انتظام",
        "contour_text": "بہاؤ اور مٹی کے کٹاؤ کو کم کرنے کے لیے مناسب ڈھلوانی طریقے استعمال کریں۔ مون سون میں پانی کھڑا ہونے سے بچانے کے لیے نکاسی برقرار رکھیں۔",
        "soil_warning": "اہم: صرف بارش کے اعداد و شمار سے یہ معلوم نہیں ہوتا کہ آپ کی مٹی کتنا پانی محفوظ رکھ سکتی ہے۔ مٹی کی ساخت، نامیاتی مادہ، پانی جذب کرنے کی رفتار اور فیلڈ کیپیسٹی جانچنا ضروری ہے۔",
        "animation_title": "شکرگڑھ کا زرعی کیلنڈر",
        "animation_intro": "عام زرعی سرگرمیوں کے لیے ایک موسمی رہنما۔ اینیمیشن تقریباً 20 سیکنڈ میں تمام 12 مہینے دکھاتی ہے۔",
        "pause": "روکیں",
        "restart": "دوبارہ شروع کریں",
        "select_month": "مہینہ منتخب کریں",
        "annual_calendar": "سالانہ زرعی کیلنڈر",
        "activity": "تجویز کردہ سرگرمی",
        "water_advice": "پانی کا انتظام",
        "season": "موسم",
        "chat_title": "اپنے زرعی معاون سے سوال کریں",
        "chat_intro": "بارش، آبپاشی، فصلوں، مٹی کے تحفظ اور زرعی طریقوں کے بارے میں اردو یا انگریزی میں سوال کریں۔",
        "chat_placeholder": "اپنا سوال یہاں لکھیں...",
        "send": "بھیجیں",
        "clear_chat": "گفتگو صاف کریں",
        "api_missing": "چیٹ بوٹ کے لیے Gemini API key موجود نہیں۔ اسے فعال کرنے کے لیے Streamlit Secrets میں GEMINI_API_KEY شامل کریں۔",
        "api_error": "AI معاون جواب نہیں دے سکا۔ اپنی API key، ماڈل کی دستیابی اور انٹرنیٹ کنکشن چیک کریں۔",
        "chat_disclaimer": "AI کے جوابات صرف معلومات کے لیے ہیں۔ اہم زرعی فیصلوں کے لیے مقامی زرعی ماہرین سے مشورہ کریں۔",
        "summary": "صفحے کا خلاصہ",
        "summary_observatory": "یہ صفحہ منتخب مقام کے لیے گزشتہ موسمی معلومات اور اگلے چند دنوں کا موسمی اندازہ پیش کرتا ہے۔",
        "summary_modelling": "یہ ماڈل حوالہ جاتی تبخیر و تعرق اور متوقع بارش کا موازنہ کرتا ہے۔ پانی کی ممکنہ کمی ایک ابتدائی اشارہ ہے، فصل کے لیے حتمی آبپاشی کی ہدایت نہیں۔",
        "summary_calendar": "یہ کیلنڈر موسمی سرگرمیوں کے لیے عمومی رہنمائی فراہم کرتا ہے۔ اصل کاشت اور کھیت کے کام مقامی موسم، فصل کی قسم اور زرعی مشورے کے مطابق کریں۔",
        "summary_assistant": "یہ معاون عمومی زرعی معلومات فراہم کرتا ہے۔ اہم مشوروں کی تصدیق قابل اعتماد مقامی ذرائع سے کریں۔",
        "download": "ڈیٹا CSV میں ڈاؤن لوڈ کریں",
        "loading": "ڈیٹا حاصل کیا جا رہا ہے...",
        "no_data": "اس انتخاب کے لیے فی الحال ڈیٹا دستیاب نہیں۔",
        "data_note": "ڈیٹا سے متعلق وضاحت",
        "data_note_text": "NASA POWER سیٹلائٹ اور ماڈل پر مبنی موسمی معلومات فراہم کرتا ہے، یہ کھیت میں نصب سینسر نہیں ہے۔ Open-Meteo موسمی پیش گوئی فراہم کرتا ہے۔ مقامی حالات مختلف ہو سکتے ہیں۔",
        "historical_chart": "حالیہ تاریخی موسم",
        "forecast_chart": "متوقع بارش اور ET₀",
        "rainfall_trend": "سال کے لحاظ سے طویل مدتی بارش",
        "season_chart": "موسمی بارش کی تقسیم",
        "rain_mm": "بارش (ملی میٹر)",
        "et_mm": "ET₀ (ملی میٹر)",
        "year": "سال",
        "month": "مہینہ",
        "day": "تاریخ",
        "no_forecast": "فی الحال موسمی پیش گوئی دستیاب نہیں۔",
        "water_gap_note": "پانی کی ممکنہ کمی = max(ET₀ − بارش، 0)۔ اس سادہ اشارے میں فصل کا ضریب، مؤثر بارش، مٹی کی نمی یا آبپاشی کی کارکردگی شامل نہیں۔",
        "forecast_caution": "صرف اس پیش گوئی کی بنیاد پر آبپاشی شروع یا بند نہ کریں۔ کھیت کی اصل حالت اور فصل کی ضرورت بھی دیکھیں۔",
        "start": "آغاز",
        "end": "اختتام",
        "data_coverage": "دستیاب ڈیٹا کی مدت",
        "season_note": "موسمی تقسیم عمومی نوعیت کی ہے اور مقامی معلومات کے جائزے کے لیے ہے، سرکاری کاشت کی ہدایت نہیں۔",
        "footer": "پانی بینک | بہتر زرعی فیصلوں کے لیے موسمی معلومات"
    }
}


# ============================================================
# 3. TRANSLATION HELPER AND DESIGN
# ============================================================

if "language" not in st.session_state:
    st.session_state.language = "English"

def tr(key):
    return TRANSLATIONS[st.session_state.language].get(
        key, TRANSLATIONS["English"].get(key, key)
    )

def is_urdu():
    return st.session_state.language == "اردو"

st.markdown("""
<style>
    .stApp {
        background: linear-gradient(135deg, #f3faff 0%, #e8f4ff 45%, #ffffff 100%);
    }

    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #dcefff 0%, #f5fbff 100%);
        border-right: 1px solid #c9e5fa;
    }

    .hero {
        background: linear-gradient(120deg, #0879bd, #54b9e8);
        padding: 28px 30px;
        border-radius: 18px;
        color: white;
        margin-bottom: 20px;
        box-shadow: 0 5px 18px rgba(0, 100, 170, 0.12);
    }

    .hero h1 {
        color: white;
        font-size: 38px;
        margin: 0;
    }

    .hero p {
        color: white;
        font-size: 16px;
        margin-top: 8px;
        margin-bottom: 0;
    }

    .info-card {
        background: white;
        border: 1px solid #d5eafa;
        border-radius: 14px;
        padding: 18px;
        min-height: 135px;
        box-shadow: 0 3px 12px rgba(0, 90, 150, 0.05);
    }

    .info-card h4 {
        color: #0879bd;
        margin-top: 0;
    }

    .page-summary {
        background: #e6f4ff;
        border-left: 5px solid #168ac7;
        border-radius: 10px;
        padding: 15px 18px;
        margin-top: 20px;
    }

    .small-note {
        color: #4b6478;
        font-size: 13px;
    }

    .stButton button {
        border-radius: 9px;
        background: #0879bd;
        color: white;
        border: none;
    }

    .stButton button:hover {
        background: #05659f;
        color: white;
    }
</style>
""", unsafe_allow_html=True)

direction = "rtl" if is_urdu() else "ltr"
alignment = "right" if is_urdu() else "left"

st.markdown(
    f"""
    <div dir="{direction}" class="hero" style="text-align:{alignment}">
        <h1>💧 {tr("app_title")}</h1>
        <p>{tr("tagline")}</p>
    </div>
    """,
    unsafe_allow_html=True
)


# ============================================================
# 4. SIDEBAR AND LOCATION
# ============================================================

with st.sidebar:
    st.markdown("### 🌐")
    language_choice = st.radio(
        tr("language"),
        ["English", "اردو"],
        index=0 if st.session_state.language == "English" else 1,
        horizontal=True,
        key="language_selector"
    )
    st.session_state.language = language_choice

    st.divider()

    st.subheader(tr("location"))

    latitude = st.number_input(
        tr("latitude"),
        min_value=-90.0,
        max_value=90.0,
        value=32.2667,
        step=0.0001,
        format="%.4f"
    )

    longitude = st.number_input(
        tr("longitude"),
        min_value=-180.0,
        max_value=180.0,
        value=75.1667,
        step=0.0001,
        format="%.4f"
    )

    selected_date = st.date_input(
        tr("date"),
        value=date.today() - timedelta(days=2),
        max_value=date.today() - timedelta(days=1)
    )

    st.caption("📍 Shakargarh, District Narowal (default coordinates)")

    st.divider()

    page = st.radio(
        tr("navigation"),
        [
            tr("observatory"),
            tr("modelling"),
            tr("calendar"),
            tr("assistant")
        ],
        key="page_navigation"
    )


# ============================================================
# 5. NASA POWER HISTORICAL DATA
# ============================================================

NASA_URL = "https://power.larc.nasa.gov/api/temporal/daily/point"

@st.cache_data(ttl=86400, show_spinner=False)
def get_nasa_data(lat, lon, start_date, end_date):
    params = {
        "parameters": "T2M,T2M_MAX,T2M_MIN,PRECTOTCORR,RH2M,ALLSKY_SFC_SW_DWN",
        "community": "AG",
        "longitude": lon,
        "latitude": lat,
        "start": start_date.strftime("%Y%m%d"),
        "end": end_date.strftime("%Y%m%d"),
        "format": "JSON"
    }

    response = requests.get(NASA_URL, params=params, timeout=90)
    response.raise_for_status()
    payload = response.json()

    parameter_data = payload.get("properties", {}).get("parameter", {})

    if not parameter_data:
        raise ValueError("NASA POWER returned no climate parameters.")

    frames = []

    for parameter, values in parameter_data.items():
        series = pd.Series(values, name=parameter)
        frames.append(series)

    df = pd.concat(frames, axis=1)
    df.index = pd.to_datetime(df.index, format="%Y%m%d")
    df.index.name = "Date"
    df = df.reset_index()

    df = df.replace(-999, pd.NA)

    for column in df.columns:
        if column != "Date":
            df[column] = pd.to_numeric(df[column], errors="coerce")

    return df.sort_values("Date")


# ============================================================
# 6. OPEN-METEO FORECAST
# ============================================================

@st.cache_data(ttl=3600, show_spinner=False)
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

    data = response.json()
    daily = data.get("daily", {})

    if not daily or "time" not in daily:
        raise ValueError("Forecast data unavailable.")

    df = pd.DataFrame({
        "Date": pd.to_datetime(daily["time"]),
        "Max Temperature": daily.get("temperature_2m_max"),
        "Min Temperature": daily.get("temperature_2m_min"),
        "Rainfall": daily.get("precipitation_sum"),
        "ET0": daily.get("et0_fao_evapotranspiration")
    })

    df["Water Gap"] = (
        df["ET0"].fillna(0) - df["Rainfall"].fillna(0)
    ).clip(lower=0)

    return df


# ============================================================
# 7. 40-YEAR RAINFALL DATA
# ============================================================

@st.cache_data(ttl=86400, show_spinner=False)
def get_long_term_rainfall(lat, lon):
    end_date = date.today() - timedelta(days=2)

    # Use a calendar-year offset rather than assuming every year
    # contains exactly 365 days.
    start_year = end_date.year - 40
    start_date = date(start_year, end_date.month, end_date.day)

    df = get_nasa_data(lat, lon, start_date, end_date)

    if "PRECTOTCORR" not in df.columns:
        raise ValueError("Rainfall parameter unavailable.")

    df = df[["Date", "PRECTOTCORR"]].copy()
    df = df.rename(columns={"PRECTOTCORR": "Rainfall"})
    df["Rainfall"] = pd.to_numeric(df["Rainfall"], errors="coerce")
    df = df.dropna(subset=["Rainfall"])

    df["Year"] = df["Date"].dt.year
    df["Month"] = df["Date"].dt.month

    # Approximate seasonal grouping for regional exploration.
    df["Season"] = df["Month"].apply(
        lambda m: "Monsoon" if m in [6, 7, 8, 9]
        else "Winter" if m in [12, 1, 2]
        else "Other"
    )

    annual = (
        df.groupby("Year")["Rainfall"]
        .sum()
        .reset_index(name="Annual Rainfall")
    )

    seasonal = (
        df.groupby(["Year", "Season"])["Rainfall"]
        .sum()
        .reset_index(name="Seasonal Rainfall")
    )

    monthly = (
        df.groupby(["Year", "Month"])["Rainfall"]
        .sum()
        .reset_index(name="Monthly Rainfall")
    )

    average_monthly = (
        monthly.groupby("Month")["Monthly Rainfall"]
        .mean()
        .reset_index()
    )

    return df, annual, seasonal, average_monthly


# ============================================================
# 8. AGRICULTURAL CALENDAR
# ============================================================

calendar_data = [
    {
        "month": "January", "month_ur": "جنوری",
        "season": "Winter", "season_ur": "سردی",
        "activity": "Monitor wheat growth and maintain suitable soil moisture.",
        "activity_ur": "گندم کی نشوونما کا جائزہ لیں اور مٹی کی مناسب نمی برقرار رکھیں۔",
        "detail": "Inspect fields and check for weeds and crop stress.",
        "detail_ur": "کھیت کا معائنہ کریں اور جڑی بوٹیوں یا فصل کے دباؤ کو دیکھیں۔",
        "water": "Avoid unnecessary irrigation; check field moisture first.",
        "water_ur": "غیر ضروری آبپاشی سے گریز کریں اور پہلے مٹی کی نمی دیکھیں۔",
        "emoji": "🌾"
    },
    {
        "month": "February", "month_ur": "فروری",
        "season": "Winter", "season_ur": "سردی",
        "activity": "Continue wheat monitoring and plan spring field operations.",
        "activity_ur": "گندم کی نگرانی جاری رکھیں اور بہار کے کھیتوں کے کام کی منصوبہ بندی کریں۔",
        "detail": "Observe crop growth and prepare for seasonal transitions.",
        "detail_ur": "فصل کی نشوونما دیکھیں اور موسم کی تبدیلی کے لیے تیاری کریں۔",
        "water": "Use irrigation according to crop stage and actual soil moisture.",
        "water_ur": "فصل کے مرحلے اور مٹی کی اصل نمی کے مطابق آبپاشی کریں۔",
        "emoji": "🌱"
    },
    {
        "month": "March", "month_ur": "مارچ",
        "season": "Spring", "season_ur": "بہار",
        "activity": "Monitor wheat maturity and prepare for harvesting.",
        "activity_ur": "گندم کی پختگی کا جائزہ لیں اور کٹائی کی تیاری کریں۔",
        "detail": "Check crop condition and arrange harvesting resources.",
        "detail_ur": "فصل کی حالت دیکھیں اور کٹائی کے وسائل کا انتظام کریں۔",
        "water": "Avoid water stress during sensitive crop stages.",
        "water_ur": "فصل کے حساس مراحل میں پانی کی کمی سے بچیں۔",
        "emoji": "🌾"
    },
    {
        "month": "April", "month_ur": "اپریل",
        "season": "Spring", "season_ur": "بہار",
        "activity": "Wheat harvesting and post-harvest field management.",
        "activity_ur": "گندم کی کٹائی اور کٹائی کے بعد کھیت کا انتظام۔",
        "detail": "Manage crop residues responsibly and prepare fields for the next crop.",
        "detail_ur": "فصل کی باقیات کو ذمہ داری سے سنبھالیں اور اگلی فصل کے لیے زمین تیار کریں۔",
        "water": "Protect soil moisture and avoid residue burning.",
        "water_ur": "مٹی کی نمی محفوظ رکھیں اور باقیات جلانے سے گریز کریں۔",
        "emoji": "🚜"
    },
    {
        "month": "May", "month_ur": "مئی",
        "season": "Summer", "season_ur": "گرمی",
        "activity": "Prepare land and plan rice nursery operations.",
        "activity_ur": "زمین تیار کریں اور دھان کی پنیری کی منصوبہ بندی کریں۔",
        "detail": "Prepare suitable nursery beds and check water availability.",
        "detail_ur": "مناسب پنیری کی کیاریاں تیار کریں اور پانی کی دستیابی دیکھیں۔",
        "water": "Plan water use carefully during hot and dry conditions.",
        "water_ur": "گرمی اور خشک موسم میں پانی کا احتیاط سے استعمال کریں۔",
        "emoji": "☀️"
    },
    {
        "month": "June", "month_ur": "جون",
        "season": "Monsoon", "season_ur": "مون سون",
        "activity": "Rice nursery and transplanting activities, depending on local conditions.",
        "activity_ur": "مقامی حالات کے مطابق دھان کی پنیری اور منتقلی کے کام۔",
        "detail": "Prepare fields and monitor rainfall forecasts.",
        "detail_ur": "کھیت تیار کریں اور بارش کی پیش گوئی پر نظر رکھیں۔",
        "water": "Manage irrigation and drainage together.",
        "water_ur": "آبپاشی کے ساتھ نکاسی آب کا بھی انتظام کریں۔",
        "emoji": "🌧️"
    },
    {
        "month": "July", "month_ur": "جولائی",
        "season": "Monsoon", "season_ur": "مون سون",
        "activity": "Monitor rice growth and manage weeds.",
        "activity_ur": "دھان کی نشوونما دیکھیں اور جڑی بوٹیوں کا انتظام کریں۔",
        "detail": "Inspect fields after heavy rainfall.",
        "detail_ur": "زیادہ بارش کے بعد کھیتوں کا معائنہ کریں۔",
        "water": "Prevent prolonged waterlogging and maintain safe drainage.",
        "water_ur": "زیادہ دیر پانی کھڑا ہونے سے بچائیں اور نکاسی برقرار رکھیں۔",
        "emoji": "🌧️"
    },
    {
        "month": "August", "month_ur": "اگست",
        "season": "Monsoon", "season_ur": "مون سون",
        "activity": "Continue rice field monitoring and crop protection.",
        "activity_ur": "دھان کے کھیتوں کی نگرانی اور فصل کی حفاظت جاری رکھیں۔",
        "detail": "Check for pests, diseases and waterlogging.",
        "detail_ur": "کیڑوں، بیماریوں اور کھیت میں پانی کھڑا ہونے کا جائزہ لیں۔",
        "water": "Keep drainage channels functional during heavy rainfall.",
        "water_ur": "زیادہ بارش کے دوران نکاسی کے راستے کھلے رکھیں۔",
        "emoji": "🌾"
    },
    {
        "month": "September", "month_ur": "ستمبر",
        "season": "Monsoon", "season_ur": "مون سون",
        "activity": "Monitor rice maturity and prepare for harvesting.",
        "activity_ur": "دھان کی پختگی دیکھیں اور کٹائی کی تیاری کریں۔",
        "detail": "Observe crop condition and plan harvest operations.",
        "detail_ur": "فصل کی حالت دیکھیں اور کٹائی کی منصوبہ بندی کریں۔",
        "water": "Manage excess rainfall and avoid unnecessary irrigation.",
        "water_ur": "اضافی بارش کا انتظام کریں اور غیر ضروری آبپاشی سے بچیں۔",
        "emoji": "🌱"
    },
    {
        "month": "October", "month_ur": "اکتوبر",
        "season": "Autumn", "season_ur": "خزاں",
        "activity": "Rice harvesting and preparation for winter crops.",
        "activity_ur": "دھان کی کٹائی اور سردیوں کی فصلوں کی تیاری۔",
        "detail": "Prepare fields for the next crop and manage residues.",
        "detail_ur": "اگلی فصل کے لیے زمین تیار کریں اور باقیات کا انتظام کریں۔",
        "water": "Conserve suitable soil moisture and assess field drainage.",
        "water_ur": "مٹی کی مناسب نمی محفوظ رکھیں اور نکاسی کا جائزہ لیں۔",
        "emoji": "🚜"
    },
    {
        "month": "November", "month_ur": "نومبر",
        "season": "Winter preparation", "season_ur": "سردیوں کی تیاری",
        "activity": "Wheat sowing, subject to local planting windows.",
        "activity_ur": "مقامی کاشت کے وقت کے مطابق گندم کی بوائی۔",
        "detail": "Prepare a suitable seedbed and follow local agronomic advice.",
        "detail_ur": "مناسب بیج کیاری تیار کریں اور مقامی زرعی مشورے پر عمل کریں۔",
        "water": "Ensure suitable moisture for germination without waterlogging.",
        "water_ur": "اگاؤ کے لیے مناسب نمی رکھیں اور پانی کھڑا نہ ہونے دیں۔",
        "emoji": "🌱"
    },
    {
        "month": "December", "month_ur": "دسمبر",
        "season": "Winter", "season_ur": "سردی",
        "activity": "Monitor wheat establishment and early growth.",
        "activity_ur": "گندم کے اگاؤ اور ابتدائی نشوونما کا جائزہ لیں۔",
        "detail": "Check crop establishment and field conditions.",
        "detail_ur": "فصل کے اگاؤ اور کھیت کی حالت دیکھیں۔",
        "water": "Irrigate only when field conditions and crop stage indicate a need.",
        "water_ur": "آبپاشی صرف اس وقت کریں جب کھیت کی حالت اور فصل کا مرحلہ ضرورت ظاہر کرے۔",
        "emoji": "🌾"
    }
]


# ============================================================
# 9. 20-SECOND SEASONAL ANIMATION
# ============================================================

def show_seasonal_animation():
    urdu = is_urdu()

    months = []

    for item in calendar_data:
        months.append({
            "month": item["month_ur"] if urdu else item["month"],
            "season": item["season_ur"] if urdu else item["season"],
            "activity": item["activity_ur"] if urdu else item["activity"],
            "detail": item["detail_ur"] if urdu else item["detail"],
            "water": item["water_ur"] if urdu else item["water"],
            "emoji": item["emoji"]
        })

    months_json = json.dumps(months, ensure_ascii=False)

    direction = "rtl" if urdu else "ltr"
    align = "right" if urdu else "left"
    pause_text = "جاری رکھیں" if urdu else "Pause"
    restart_text = "دوبارہ شروع کریں" if urdu else "Restart"
    season_label = "موسم" if urdu else "Season"
    activity_label = "سرگرمی" if urdu else "Activity"
    water_label = "پانی کا انتظام" if urdu else "Water management"

    animation_html = """
    <html>
    <head>
    <meta charset="UTF-8">
    <style>
        body {
            margin: 0;
            font-family: Arial, sans-serif;
            background: linear-gradient(120deg, #e1f3ff, #ffffff);
        }
        .stage {
            padding: 24px;
            border: 1px solid #c6e7fa;
            border-radius: 16px;
            background: white;
            min-height: 245px;
            color: #24455f;
            direction: DIRECTION;
            text-align: ALIGNMENT;
        }
        .emoji {
            font-size: 45px;
            margin-bottom: 8px;
        }
        .month {
            color: #0879bd;
            font-size: 29px;
            font-weight: bold;
        }
        .season {
            color: #55778d;
            margin: 7px 0 17px;
        }
        .activity {
            font-size: 17px;
            font-weight: bold;
            line-height: 1.6;
        }
        .detail, .water {
            font-size: 14px;
            line-height: 1.7;
            margin-top: 9px;
        }
        .water {
            color: #0879bd;
        }
        .progress {
            height: 7px;
            background: #e1f1fb;
            border-radius: 8px;
            margin-top: 18px;
            overflow: hidden;
        }
        .bar {
            height: 7px;
            width: 0%;
            background: #168ac7;
        }
        .controls {
            display: flex;
            gap: 10px;
            margin-top: 12px;
        }
        button {
            border: 0;
            border-radius: 8px;
            background: #0879bd;
            color: white;
            padding: 9px 16px;
            cursor: pointer;
        }
    </style>
    </head>
    <body>
        <div class="stage">
            <div class="emoji" id="emoji">🌾</div>
            <div class="month" id="month"></div>
            <div class="season" id="season"></div>
            <div class="activity" id="activity"></div>
            <div class="detail" id="detail"></div>
            <div class="water" id="water"></div>
            <div class="progress"><div class="bar" id="bar"></div></div>
        </div>
        <div class="controls">
            <button onclick="togglePause()" id="pauseButton">PAUSE_TEXT</button>
            <button onclick="restart()">RESTART_TEXT</button>
        </div>

        <script>
            const months = MONTHS_JSON;
            const labels = {
                season: "SEASON_LABEL",
                activity: "ACTIVITY_LABEL",
                water: "WATER_LABEL"
            };

            let index = 0;
            let paused = false;
            let timer = null;
            const interval = 20000 / 12;

            function render() {
                const item = months[index];
                document.getElementById("emoji").textContent = item.emoji;
                document.getElementById("month").textContent = item.month;
                document.getElementById("season").textContent =
                    labels.season + ": " + item.season;
                document.getElementById("activity").textContent =
                    labels.activity + ": " + item.activity;
                document.getElementById("detail").textContent = item.detail;
                document.getElementById("water").textContent =
                    labels.water + ": " + item.water;
                document.getElementById("bar").style.width =
                    ((index + 1) / 12 * 100) + "%";
            }

            function next() {
                if (!paused) {
                    index = (index + 1) % months.length;
                    render();
                }
            }

            function startTimer() {
                clearInterval(timer);
                timer = setInterval(next, interval);
            }

            function togglePause() {
                paused = !paused;
                document.getElementById("pauseButton").textContent =
                    paused ? "RESUME_TEXT" : "PAUSE_TEXT";
            }

            function restart() {
                index = 0;
                paused = false;
                document.getElementById("pauseButton").textContent = "PAUSE_TEXT";
                render();
                startTimer();
            }

            render();
            startTimer();
        </script>
    </body>
    </html>
    """

    animation_html = (
        animation_html
        .replace("DIRECTION", direction)
        .replace("ALIGNMENT", align)
        .replace("MONTHS_JSON", months_json)
        .replace("PAUSE_TEXT", pause_text)
        .replace("RESTART_TEXT", restart_text)
        .replace("SEASON_LABEL", season_label)
        .replace("ACTIVITY_LABEL", activity_label)
        .replace("WATER_LABEL", water_label)
    )

    components.html(animation_html, height=365, scrolling=False)


# ============================================================
# 10. REUSABLE PAGE SUMMARY
# ============================================================

def show_summary(text):
    st.markdown(
        f"""
        <div class="page-summary" dir="{direction}" style="text-align:{alignment}">
            <strong>📝 {tr("summary")}</strong><br>
            {text}
        </div>
        """,
        unsafe_allow_html=True
    )


# ============================================================
# 11. PAGE ONE: WATER OBSERVATORY
# ============================================================

if page == tr("observatory"):

    st.header("🌍 " + tr("observatory"))

    st.write(tr("historical"))

    historical_start = selected_date - timedelta(days=29)

    try:
        with st.spinner(tr("loading")):
            historical_df = get_nasa_data(
                latitude, longitude, historical_start, selected_date
            )

        if historical_df.empty:
            st.warning(tr("no_data"))
        else:
            selected_row = historical_df.iloc[-1]

            metric_columns = st.columns(4)

            metric_values = [
                ("T2M", tr("temperature"), "°C"),
                ("PRECTOTCORR", tr("rainfall"), "mm"),
                ("RH2M", tr("humidity"), "%"),
                ("ALLSKY_SFC_SW_DWN", tr("solar"), "kWh/m²/day")
            ]

            for col, (field, label, unit) in zip(metric_columns, metric_values):
                value = selected_row.get(field)

                if pd.notna(value):
                    col.metric(label, f"{value:.2f} {unit}")
                else:
                    col.metric(label, "N/A")

            st.subheader(tr("historical_chart"))

            chart_columns = [
                c for c in ["T2M", "PRECTOTCORR", "RH2M"]
                if c in historical_df.columns
            ]

            chart_df = historical_df[["Date"] + chart_columns].melt(
                id_vars="Date",
                var_name="Climate Variable",
                value_name="Value"
            )

            fig = px.line(
                chart_df,
                x="Date",
                y="Value",
                color="Climate Variable",
                markers=True,
                title=tr("historical_chart")
            )

            fig.update_layout(
                plot_bgcolor="white",
                paper_bgcolor="rgba(0,0,0,0)",
                hovermode="x unified"
            )

            st.plotly_chart(fig, use_container_width=True)

            st.download_button(
                tr("download"),
                historical_df.to_csv(index=False).encode("utf-8"),
                file_name="pani_bank_historical_data.csv",
                mime="text/csv"
            )

    except Exception as error:
        st.error(f"{tr('no_data')} ({str(error)[:180]})")

    st.divider()

    st.subheader(tr("forecast"))

    try:
        forecast_df = get_forecast(latitude, longitude)

        forecast_columns = st.columns(4)

        forecast_columns[0].metric(
            tr("max_temp"),
            f"{forecast_df['Max Temperature'].max():.1f} °C"
        )
        forecast_columns[1].metric(
            tr("min_temp"),
            f"{forecast_df['Min Temperature'].min():.1f} °C"
        )
        forecast_columns[2].metric(
            tr("rainfall"),
            f"{forecast_df['Rainfall'].sum():.1f} mm"
        )
        forecast_columns[3].metric(
            tr("water_gap"),
            f"{forecast_df['Water Gap'].sum():.1f} mm"
        )

        forecast_chart = forecast_df.melt(
            id_vars="Date",
            value_vars=["Rainfall", "ET0"],
            var_name="Variable",
            value_name="Amount"
        )

        forecast_fig = px.bar(
            forecast_chart,
            x="Date",
            y="Amount",
            color="Variable",
            barmode="group",
            title=tr("forecast_chart")
        )

        forecast_fig.update_layout(
            plot_bgcolor="white",
            paper_bgcolor="rgba(0,0,0,0)"
        )

        st.plotly_chart(forecast_fig, use_container_width=True)

        st.dataframe(forecast_df, use_container_width=True)

    except Exception:
        st.warning(tr("no_forecast"))

    with st.expander(tr("data_note")):
        st.write(tr("data_note_text"))

    show_summary(tr("summary_observatory"))


# ============================================================
# 12. PAGE TWO: WATER MODELLING
# ============================================================

elif page == tr("modelling"):

    st.header("💧 " + tr("model_title"))
    st.write(tr("model_intro"))

    try:
        forecast_df = get_forecast(latitude, longitude)

        st.subheader(tr("forecast_chart"))

        model_fig = px.bar(
            forecast_df,
            x="Date",
            y=["Rainfall", "ET0"],
            barmode="group",
            labels={
                "value": "mm",
                "variable": "Climate variable"
            }
        )

        model_fig.update_layout(
            plot_bgcolor="white",
            paper_bgcolor="rgba(0,0,0,0)"
        )

        st.plotly_chart(model_fig, use_container_width=True)

        st.subheader(tr("water_gap"))

        model_df = forecast_df.copy()

        st.dataframe(
            model_df[["Date", "Rainfall", "ET0", "Water Gap"]],
            use_container_width=True
        )

        st.metric(
            tr("water_gap"),
            f"{model_df['Water Gap'].sum():.2f} mm"
        )

        st.info(tr("water_gap_note"))
        st.warning(tr("forecast_caution"))

        st.download_button(
            tr("download"),
            model_df.to_csv(index=False).encode("utf-8"),
            file_name="pani_bank_water_model.csv",
            mime="text/csv"
        )

    except Exception:
        st.warning(tr("no_forecast"))

    st.divider()

    st.subheader(tr("rainfall_analysis"))
    st.write(tr("rainfall_intro"))

    try:
        with st.spinner(tr("loading")):
            daily_rain, annual_rain, seasonal_rain, monthly_rain = (
                get_long_term_rainfall(latitude, longitude)
            )

        if not annual_rain.empty:
            first_year = int(annual_rain["Year"].min())
            last_year = int(annual_rain["Year"].max())

            st.caption(
                f"{tr('data_coverage')}: {first_year}–{last_year}"
            )

            annual_fig = px.line(
                annual_rain,
                x="Year",
                y="Annual Rainfall",
                markers=True,
                title=tr("rainfall_trend"),
                labels={
                    "Year": tr("year"),
                    "Annual Rainfall": tr("rain_mm")
                }
            )

            annual_fig.update_layout(
                plot_bgcolor="white",
                paper_bgcolor="rgba(0,0,0,0)"
            )

            st.plotly_chart(annual_fig, use_container_width=True)

            seasonal_average = (
                seasonal_rain.groupby("Season")["Seasonal Rainfall"]
                .mean()
                .reset_index()
            )

            season_names = {
                "Monsoon": tr("monsoon"),
                "Winter": tr("winter"),
                "Other": tr("other")
            }

            seasonal_average["Season"] = (
                seasonal_average["Season"].map(season_names)
            )

            seasonal_fig = px.bar(
                seasonal_average,
                x="Season",
                y="Seasonal Rainfall",
                title=tr("season_chart"),
                labels={
                    "Season": tr("season"),
                    "Seasonal Rainfall": tr("rain_mm")
                }
            )

            seasonal_fig.update_layout(
                plot_bgcolor="white",
                paper_bgcolor="rgba(0,0,0,0)"
            )

            st.plotly_chart(seasonal_fig, use_container_width=True)

            st.caption(tr("season_note"))

            st.download_button(
                tr("download"),
                daily_rain.to_csv(index=False).encode("utf-8"),
                file_name="pani_bank_long_term_rainfall.csv",
                mime="text/csv"
            )

        else:
            st.warning(tr("no_data"))

    except Exception as error:
        st.warning(
            tr("no_data") + " " + str(error)[:180]
        )

    st.divider()

    st.subheader(tr("retention_title"))
    st.write(tr("retention_intro"))

    retention_cards = [
        ("mulching", "mulching_text"),
        ("compost", "compost_text"),
        ("residue", "residue_text"),
        ("cover", "cover_text"),
        ("harvesting", "harvesting_text"),
        ("contour", "contour_text")
    ]

    for i in range(0, len(retention_cards), 2):
        left, right = st.columns(2)

        for column, (heading, description) in zip(
            [left, right], retention_cards[i:i + 2]
        ):
            with column:
                st.markdown(
                    f"""
                    <div class="info-card" dir="{direction}"
                         style="text-align:{alignment}; margin-bottom:12px">
                        <h4>🌱 {tr(heading)}</h4>
                        <p>{tr(description)}</p>
                    </div>
                    """,
                    unsafe_allow_html=True
                )

    st.warning(tr("soil_warning"))

    with st.expander(tr("science")):
        st.write(tr("science_text"))

    st.divider()

    st.subheader("👩‍🌾 " + tr("farmers"))
    col1, col2, col3 = st.columns(3)

    with col1:
        st.markdown(
            f"""
            <div class="info-card" dir="{direction}">
                <h4>🌾 {tr("farmers")}</h4>
                <p>{tr("farmer_text")}</p>
            </div>
            """,
            unsafe_allow_html=True
        )

    with col2:
        st.markdown(
            f"""
            <div class="info-card" dir="{direction}">
                <h4>🎓 {tr("students")}</h4>
                <p>{tr("student_text")}</p>
            </div>
            """,
            unsafe_allow_html=True
        )

    with col3:
        st.markdown(
            f"""
            <div class="info-card" dir="{direction}">
                <h4>🔬 {tr("researchers")}</h4>
                <p>{tr("researcher_text")}</p>
            </div>
            """,
            unsafe_allow_html=True
        )

    show_summary(tr("summary_modelling"))


# ============================================================
# 13. PAGE THREE: SEASONAL AGRICULTURE
# ============================================================

elif page == tr("calendar"):

    st.header("🌱 " + tr("animation_title"))
    st.write(tr("animation_intro"))

    show_seasonal_animation()

    st.divider()

    st.subheader(tr("annual_calendar"))

    month_names = [
        item["month_ur"] if is_urdu() else item["month"]
        for item in calendar_data
    ]

    selected_month_name = st.selectbox(
        tr("select_month"),
        month_names
    )

    selected_index = month_names.index(selected_month_name)
    month_info = calendar_data[selected_index]

    month_season = (
        month_info["season_ur"] if is_urdu()
        else month_info["season"]
    )
    month_activity = (
        month_info["activity_ur"] if is_urdu()
        else month_info["activity"]
    )
    month_detail = (
        month_info["detail_ur"] if is_urdu()
        else month_info["detail"]
    )
    month_water = (
        month_info["water_ur"] if is_urdu()
        else month_info["water"]
    )

    st.markdown(
        f"""
        <div class="info-card" dir="{direction}"
             style="text-align:{alignment}">
            <h2>{month_info['emoji']} {selected_month_name}</h2>
            <p><strong>{tr('season')}:</strong> {month_season}</p>
            <p><strong>{tr('activity')}:</strong> {month_activity}</p>
            <p>{month_detail}</p>
            <p><strong>{tr('water_advice')}:</strong> {month_water}</p>
        </div>
        """,
        unsafe_allow_html=True
    )

    st.divider()

    for item in calendar_data:
        month = item["month_ur"] if is_urdu() else item["month"]
        season = item["season_ur"] if is_urdu() else item["season"]
        activity = item["activity_ur"] if is_urdu() else item["activity"]

        with st.expander(f"{item['emoji']} {month} — {season}"):
            st.write(activity)

    st.caption(tr("season_note"))

    show_summary(tr("summary_calendar"))


# ============================================================
# 14. PAGE FOUR: GEMINI AI AGRICULTURE ASSISTANT
# ============================================================

elif page == tr("assistant"):

    st.header("🤖 " + tr("chat_title"))
    st.write(tr("chat_intro"))

    api_key = None

    try:
        api_key = st.secrets.get("GEMINI_API_KEY")
    except Exception:
        pass

    if not api_key:
        api_key = os.getenv("GEMINI_API_KEY")

    model_name = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")

    if not GEMINI_AVAILABLE:
        st.error(
            "Gemini package is missing. Add google-genai to requirements.txt."
        )

    elif not api_key:
        st.info(tr("api_missing"))

    else:
        if "chat_history" not in st.session_state:
            st.session_state.chat_history = []

        for message in st.session_state.chat_history:
            with st.chat_message(message["role"]):
                st.markdown(message["content"])

        user_question = st.chat_input(tr("chat_placeholder"))

        if user_question:
            st.session_state.chat_history.append({
                "role": "user",
                "content": user_question
            })

            with st.chat_message("user"):
                st.markdown(user_question)

            try:
                client = genai.Client(api_key=api_key)

                language_instruction = (
                    "Respond in Urdu. Use clear, accessible language."
                    if is_urdu()
                    else "Respond in English. Use clear, accessible language."
                )

                context = f"""
                The application is Pani Bank, an agricultural climate
                information tool. Its default location is Shakargarh,
                District Narowal, Pakistan.

                The application may use NASA POWER historical gridded
                climate data and Open-Meteo weather forecasts.

                Important scientific limitations:
                - The application does not directly measure field soil moisture.
                - ET0 is reference evapotranspiration, not exact crop water demand.
                - Crop ET is often estimated using ETc = Kc × ET0.
                - Actual irrigation needs depend on crop stage, soil properties,
                  effective rainfall, root depth and irrigation efficiency.
                - Rainfall alone cannot establish flood risk or soil water retention.
                - Do not invent local measurements, soil test results or forecasts.

                Provide practical, cautious agricultural information.
                Distinguish general guidance from verified local data.
                Encourage users to consult local agricultural extension
                services for high-impact farming decisions.

                {language_instruction}
                """

                contents = []

                for old_message in st.session_state.chat_history[-10:]:
                    contents.append({
                        "role": (
                            "user" if old_message["role"] == "user"
                            else "model"
                        ),
                        "parts": [{"text": old_message["content"]}]
                    })

                with st.chat_message("assistant"):
                    with st.spinner("Thinking..."):
                        response = client.models.generate_content(
                            model=model_name,
                            contents=contents,
                            config=types.GenerateContentConfig(
                                system_instruction=context,
                                temperature=0.5
                            )
                        )

                        answer = response.text or tr("api_error")
                        st.markdown(answer)

                st.session_state.chat_history.append({
                    "role": "assistant",
                    "content": answer
                })

            except Exception:
                st.error(tr("api_error"))

        if st.button(tr("clear_chat")):
            st.session_state.chat_history = []
            st.rerun()

        st.caption(tr("chat_disclaimer"))

    show_summary(tr("summary_assistant"))


# ============================================================
# 15. FOOTER
# ============================================================

st.divider()

st.markdown(
    f"""
    <div style="text-align:center; color:#5c7890; padding:10px"
         dir="{direction}">
        💧 <strong>{tr("footer")}</strong>
        <br>
        <small>NASA POWER • Open-Meteo • Gemini AI</small>
    </div>
    """,
    unsafe_allow_html=True
)
