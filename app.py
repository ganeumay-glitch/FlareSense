import math
from io import StringIO

import folium
import pandas as pd
import requests
import streamlit as st
from streamlit_folium import st_folium

st.set_page_config(page_title="FlareSense | Wildfire Intelligence", page_icon="🔥", layout="wide", initial_sidebar_state="expanded")

# ---------- Brand and visual system ----------
BG = "#08130F"
PANEL = "#102019"
PANEL_2 = "#14271F"
TEXT = "#F1F5F0"
MUTED = "#9AAEA2"
GREEN = "#A7D6A0"
ORANGE = "#FF9A52"
RED = "#FF6B57"

st.markdown(f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@500;600;700;800&display=swap');
:root {{ color-scheme: dark; }}
html, body, [class*="css"] {{ font-family: 'DM Sans', sans-serif; }}
.stApp {{ background: radial-gradient(ellipse at 78% 0%, #183326 0%, {BG} 48%); color: {TEXT}; }}
[data-testid="stHeader"] {{ background: rgba(8,19,15,.88); }}
.block-container {{ max-width: 1500px; padding-top: 1.25rem; padding-bottom: 2.8rem; }}
section[data-testid="stSidebar"] {{ background: #0B1912; border-right: 1px solid #20372A; }}
section[data-testid="stSidebar"] .block-container {{ padding-top: 1.5rem; }}
h1,h2,h3 {{ font-family: 'Manrope', sans-serif !important; letter-spacing: -.035em; color: {TEXT}; }}
h1 {{ font-size: 2.35rem !important; font-weight: 800 !important; }}
h2 {{ font-size: 1.35rem !important; font-weight: 700 !important; }}
h3 {{ font-size: 1.02rem !important; font-weight: 700 !important; }}
p, label, span {{ color: inherit; }}
.small-muted {{ color: {MUTED}; font-size: .86rem; }}
.brand {{ display:flex; align-items:center; gap:11px; margin: 0 0 1.5rem 0; }}
.brand-mark {{ width:42px; height:42px; border-radius:14px; display:flex; align-items:center; justify-content:center; background:linear-gradient(145deg,#F9B36B,#F36B43); box-shadow:0 8px 26px #f36b4333; font-size:23px; }}
.brand-name {{ font-family:'Manrope',sans-serif; font-size:1.3rem; font-weight:800; letter-spacing:-.04em; color:{TEXT}; }}
.brand-sub {{ color:{MUTED}; font-size:.72rem; margin-top:-3px; letter-spacing:.06em; text-transform:uppercase; }}
.hero {{ background:linear-gradient(115deg,#173526 0%,#10251B 58%,#1B2A1D 100%); border:1px solid #2C4A35; border-radius:22px; padding:25px 28px; margin-bottom:18px; position:relative; overflow:hidden; }}
.hero:after {{ content:' '; position:absolute; width:240px; height:240px; right:-65px; top:-130px; border-radius:50%; background:#E88A4930; filter:blur(2px); }}
.hero-kicker {{ color:#B9D9B3; text-transform:uppercase; font-size:.72rem; letter-spacing:.16em; font-weight:700; }}
.hero-title {{ font-family:'Manrope',sans-serif; font-size:2rem; font-weight:800; letter-spacing:-.05em; margin:7px 0 5px; color:#F5F8F2; }}
.hero-copy {{ color:#C2D1C4; max-width:700px; font-size:.95rem; }}
.pill {{ display:inline-block; padding:5px 10px; border:1px solid #3B6046; border-radius:99px; color:#C7E4C1; font-size:.72rem; font-weight:700; background:#183B29; }}
.metric-card {{ background:linear-gradient(145deg,#14271F,#102019); border:1px solid #294333; border-radius:17px; padding:17px 18px; min-height:112px; }}
.metric-label {{ color:{MUTED}; font-size:.78rem; font-weight:600; }}
.metric-value {{ font-family:'Manrope',sans-serif; font-size:1.8rem; line-height:1.35; font-weight:800; color:{TEXT}; margin-top:5px; }}
.metric-foot {{ color:#8DA895; font-size:.72rem; margin-top:2px; }}
.panel {{ background:{PANEL}; border:1px solid #263F30; border-radius:18px; padding:18px 20px; }}
.section-head {{ display:flex; align-items:center; justify-content:space-between; margin: 1.25rem 0 .7rem; }}
.section-note {{ color:{MUTED}; font-size:.8rem; }}
div[data-testid="stTabs"] button {{ color:#AFC2B2; }}
div[data-testid="stTabs"] button[aria-selected="true"] {{ color:#D8F0D0; border-bottom-color:{GREEN}; }}
.stButton button, .stDownloadButton button {{ border-radius:11px; border:1px solid #45664B; background:#1D3A29; color:#EAF5E7; font-weight:700; }}
.stButton button:hover, .stDownloadButton button:hover {{ border-color:{GREEN}; color:white; background:#254A32; }}
.stTextInput input, .stSelectbox div[data-baseweb="select"] > div {{ background:#102019; border-color:#35513D; border-radius:10px; }}
.stSlider [data-testid="stThumbValue"] {{ color:{GREEN}; }}
div[data-testid="stDataFrame"] {{ border:1px solid #294333; border-radius:13px; overflow:hidden; }}
.stAlert {{ border-radius:13px; }}
hr {{ border-color:#294333; }}
footer {{ visibility:hidden; }}
</style>
""", unsafe_allow_html=True)

FIRMS_URL = "https://firms.modaps.eosdis.nasa.gov/api/area/csv/{key}/{source}/world/1"
WEATHER_URL = "https://api.open-meteo.com/v1/forecast"

@st.cache_data(ttl=900, show_spinner=False)
def get_firms_data(map_key: str, source: str) -> pd.DataFrame:
    response = requests.get(FIRMS_URL.format(key=map_key, source=source), timeout=60)
    response.raise_for_status()
    df = pd.read_csv(StringIO(response.text))
    if df.empty:
        return df
    for col in ["latitude", "longitude"]:
        if col not in df.columns:
            raise ValueError(f"NASA response is missing the expected {col} column.")
    for col in ["latitude", "longitude", "frp"]:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")
    if "confidence" not in df.columns:
        df["confidence"] = "—"
    if "frp" not in df.columns:
        df["frp"] = 0.0
    return df.dropna(subset=["latitude", "longitude"]).reset_index(drop=True)

@st.cache_data(ttl=1800, show_spinner=False)
def get_weather(lat: float, lon: float) -> dict:
    params = {"latitude": lat, "longitude": lon,
              "current": "temperature_2m,relative_humidity_2m,precipitation,wind_speed_10m,wind_direction_10m",
              "timezone": "auto"}
    response = requests.get(WEATHER_URL, params=params, timeout=25)
    response.raise_for_status()
    return response.json()


def demo_data() -> pd.DataFrame:
    # Clearly labelled illustrative records so the interface can be explored before adding a NASA key.
    return pd.DataFrame([
        {"latitude":-2.55,"longitude":118.20,"confidence":"high","frp":18.6,"acq_date":"Demo","acq_time":"—","satellite":"Demo VIIRS","daynight":"D"},
        {"latitude":-3.72,"longitude":102.45,"confidence":"nominal","frp":8.4,"acq_date":"Demo","acq_time":"—","satellite":"Demo VIIRS","daynight":"D"},
        {"latitude":-1.18,"longitude":121.10,"confidence":"high","frp":24.1,"acq_date":"Demo","acq_time":"—","satellite":"Demo VIIRS","daynight":"N"},
        {"latitude":-0.82,"longitude":113.65,"confidence":"low","frp":3.2,"acq_date":"Demo","acq_time":"—","satellite":"Demo VIIRS","daynight":"D"},
        {"latitude":1.35,"longitude":110.55,"confidence":"nominal","frp":11.7,"acq_date":"Demo","acq_time":"—","satellite":"Demo VIIRS","daynight":"D"},
        {"latitude":-4.25,"longitude":116.80,"confidence":"high","frp":31.5,"acq_date":"Demo","acq_time":"—","satellite":"Demo VIIRS","daynight":"N"},
    ])


def confidence_points(value) -> int:
    text = str(value).strip().lower()
    return 25 if text in ("h", "high") else 15 if text in ("n", "nominal") else 5


def assess_priority(row: pd.Series, weather: dict, sensor_temp: int, sensor_smoke: int):
    confidence = confidence_points(row.get("confidence", ""))
    frp = max(float(row.get("frp", 0) or 0), 0)
    thermal = min(25, int(frp * 2))
    current = weather.get("current", {}) if weather else {}
    temp = current.get("temperature_2m")
    humidity = current.get("relative_humidity_2m")
    wind = current.get("wind_speed_10m")
    weather_points = (8 if temp is not None and temp >= 30 else 0) + (9 if humidity is not None and humidity <= 35 else 0) + (8 if wind is not None and wind >= 20 else 0)
    sensor_points = (12 if sensor_temp >= 45 else 7 if sensor_temp >= 35 else 0) + (13 if sensor_smoke >= 150 else 7 if sensor_smoke >= 75 else 0)
    score = min(100, confidence + thermal + weather_points + sensor_points)
    label = "High review priority" if score >= 70 else "Moderate review priority" if score >= 40 else "Lower review priority"
    return score, label, [
        ("Satellite confidence", confidence, 25),
        ("Thermal signal (FRP)", thermal, 25),
        ("Weather context", weather_points, 25),
        ("Local sensor input", sensor_points, 25),
    ]


def safe_value(row, col, default="—"):
    value = row.get(col, default)
    return default if pd.isna(value) else str(value)


def metric_card(label, value, foot, accent=GREEN):
    st.markdown(f'''<div class="metric-card"><div class="metric-label">{label}</div><div class="metric-value" style="color:{accent}">{value}</div><div class="metric-foot">{foot}</div></div>''', unsafe_allow_html=True)

# ---------- Sidebar ----------
with st.sidebar:
    st.markdown('''<div class="brand"><div class="brand-mark">🔥</div><div><div class="brand-name">FlareSense</div><div class="brand-sub">Wildfire intelligence</div></div></div>''', unsafe_allow_html=True)
    st.markdown('<div class="small-muted" style="margin-bottom:8px">WORKSPACE</div>', unsafe_allow_html=True)
    page = st.radio("Navigate", ["Overview", "Fire map", "Monitoring", "Alerts & data"], label_visibility="collapsed")
    st.divider()
    st.markdown("**Data connection**")
    mode = st.radio("Data mode", ["Demo preview", "NASA live data"], help="Demo preview uses illustrative records. NASA live data requires a free FIRMS MAP_KEY.")
    map_key = ""
    source = "VIIRS_SNPP_NRT"
    if mode == "NASA live data":
        map_key = st.text_input("NASA FIRMS MAP_KEY", type="password", help="Your key is used for this session and is not saved by this app.")
        source = st.selectbox("Satellite source", ["VIIRS_SNPP_NRT", "VIIRS_NOAA20_NRT", "VIIRS_NOAA21_NRT", "MODIS_NRT"])
        if st.button("Refresh satellite data", use_container_width=True):
            get_firms_data.clear()
            get_weather.clear()
            st.rerun()
        st.markdown('<div class="small-muted">Free key: <a href="https://firms.modaps.eosdis.nasa.gov/api/map_key/" target="_blank">NASA FIRMS registration ↗</a></div>', unsafe_allow_html=True)
    else:
        st.markdown('<div class="small-muted">Preview data is fictional and is only here to demonstrate the interface.</div>', unsafe_allow_html=True)
    st.divider()
    st.markdown("**Local sensor preview**")
    sensor_temp = st.slider("Temperature", 10, 90, 32, format="%d °C")
    sensor_smoke = st.slider("Smoke / PM2.5-like reading", 0, 500, 25, format="%d µg/m³")
    st.caption("Sensor values are simulated in this prototype.")

# ---------- Load records ----------
if mode == "Demo preview":
    fires = demo_data()
    data_label = "DEMO PREVIEW"
else:
    if not map_key:
        st.markdown('<div class="hero"><div class="hero-kicker">Wildfire intelligence workspace</div><div class="hero-title">See the signals. Understand the situation.</div><div class="hero-copy">Bring satellite thermal observations, local sensor context and weather conditions into one clear view.</div><div style="margin-top:16px"><span class="pill">ADD NASA MAP_KEY TO CONNECT LIVE DATA</span></div></div>', unsafe_allow_html=True)
        st.info("Add your free NASA FIRMS MAP_KEY in the left sidebar and choose **Refresh satellite data**. You can explore the layout first using Demo preview.")
        st.stop()
    try:
        with st.spinner("Connecting to NASA FIRMS and loading recent observations…"):
            fires = get_firms_data(map_key, source)
        data_label = "NASA LIVE DATA"
    except Exception as exc:
        st.error(f"NASA FIRMS data could not be loaded: {exc}")
        st.caption("Check the MAP_KEY, internet connection and selected satellite product. You can switch to Demo preview while troubleshooting.")
        st.stop()

if fires.empty:
    st.warning("No satellite detections were returned for this source and time window.")
    st.stop()

fires["frp"] = pd.to_numeric(fires.get("frp", 0), errors="coerce").fillna(0)
if "confidence" not in fires.columns:
    fires["confidence"] = "—"
high_count = fires["confidence"].astype(str).str.lower().isin(["h", "high"]).sum()
mean_frp = fires["frp"].mean()

# Weather context for selected hotspot. In preview, live weather is fetched too, with clear labelling.
selected_idx = st.session_state.get("flare_selected", 0)
selected_idx = min(max(int(selected_idx), 0), len(fires)-1)
selected = fires.iloc[selected_idx]
lat, lon = float(selected["latitude"]), float(selected["longitude"])
weather = {}
weather_error = None
try:
    weather = get_weather(round(lat, 2), round(lon, 2))
except Exception as exc:
    weather_error = str(exc)

# ---------- Shared header ----------
st.markdown(f'''<div class="hero"><div class="hero-kicker">Wildfire intelligence workspace &nbsp;·&nbsp; <span style="color:#F5B47A">{data_label}</span></div><div class="hero-title">See the signals. Understand the situation.</div><div class="hero-copy">A simple, unified view of satellite fire detections, surrounding weather and sensor context — designed to help people review potential incidents.</div></div>''', unsafe_allow_html=True)

if mode == "Demo preview":
    st.caption("Demo mode: map detections are illustrative, not real incidents. Weather context is retrieved from Open-Meteo for the selected example location. Sensor readings are simulated.")
else:
    st.caption(f"NASA FIRMS · {source.replace('_NRT','')} · recent 1-day global query. Thermal anomalies are satellite detections, not confirmed wildfire perimeters.")

# ---------- Overview ----------
if page == "Overview":
    st.markdown('<div class="section-head"><h2 style="margin:0">Situation overview</h2><span class="section-note">One glance at the current picture</span></div>', unsafe_allow_html=True)
    a,b,c,d = st.columns(4, gap="medium")
    with a: metric_card("SATELLITE DETECTIONS", f"{len(fires):,}", "Records in current view", GREEN)
    with b: metric_card("HIGH CONFIDENCE", f"{high_count:,}", "Satellite confidence label", ORANGE)
    with c: metric_card("AVERAGE FRP", f"{mean_frp:.1f} MW", "Fire radiative power", ORANGE)
    with d: metric_card("SELECTED LOCATION", f"{lat:.2f}°", f"Latitude · {lon:.2f}° longitude", GREEN)

    left, right = st.columns([1.65, 1], gap="large")
    with left:
        st.markdown('<div class="section-head"><h2 style="margin:0">Fire activity map</h2><span class="section-note">Select a marker to inspect</span></div>', unsafe_allow_html=True)
        fmap = folium.Map(location=[lat, lon] if len(fires) < 20 else [4, 115], zoom_start=5 if len(fires) < 20 else 4, tiles="CartoDB dark_matter", control_scale=True)
        for i, row in fires.head(2500).iterrows():
            conf = str(row.get("confidence", "—")).lower()
            color = "#FF705A" if conf in ("h", "high") else "#F5A65B" if conf in ("n", "nominal") else "#A8C98C"
            popup = f"<b>Satellite detection</b><br>Lat: {row['latitude']:.4f}<br>Lon: {row['longitude']:.4f}<br>Confidence: {safe_value(row,'confidence')}<br>FRP: {float(row.get('frp',0)):.1f} MW"
            folium.CircleMarker([row["latitude"],row["longitude"]], radius=5 if float(row.get("frp",0)) >= 10 else 3.5, color=color, fill=True, fill_color=color, fill_opacity=.88, weight=1, popup=folium.Popup(popup,max_width=240), tooltip=f"Detection {i+1}").add_to(fmap)
        st_folium(fmap, height=440, use_container_width=True, returned_objects=[])
        st.caption(f"Showing up to {min(len(fires),2500):,} markers for performance. Full record count: {len(fires):,}.")
    with right:
        st.markdown('<div class="section-head"><h2 style="margin:0">Selected signal</h2></div>', unsafe_allow_html=True)
        st.markdown('<div class="panel">', unsafe_allow_html=True)
        st.markdown(f"**{lat:.4f}, {lon:.4f}**  \n<span class='small-muted'>Selected hotspot coordinates</span>", unsafe_allow_html=True)
        st.divider()
        x,y = st.columns(2)
        x.metric("Confidence", safe_value(selected,"confidence"))
        y.metric("FRP", f"{float(selected.get('frp',0)):.1f} MW")
        st.markdown("**Nearby weather**")
        current = weather.get("current", {}) if weather else {}
        if current:
            x,y,z = st.columns(3)
            x.metric("Temp", f"{current.get('temperature_2m','—')}°")
            y.metric("Humidity", f"{current.get('relative_humidity_2m','—')}%")
            z.metric("Wind", f"{current.get('wind_speed_10m','—')}")
            st.caption("Open-Meteo model weather context, not a direct measurement at the fire pixel.")
        elif weather_error:
            st.caption("Weather context is temporarily unavailable.")
        st.markdown('</div>', unsafe_allow_html=True)
        st.markdown("**Review priority indicator**")
        score, label, components = assess_priority(selected, weather, sensor_temp, sensor_smoke)
        st.progress(score)
        st.markdown(f"<div style='display:flex;justify-content:space-between;align-items:center'><b style='font-size:1.5rem;color:{ORANGE if score>=70 else GREEN}'>{score}/100</b><span class='pill'>{label}</span></div>", unsafe_allow_html=True)
        st.caption("Illustrative rule-based score, not a probability, validated risk index or official warning.")

    st.markdown('<div class="section-head"><h2 style="margin:0">Latest detections</h2><span class="section-note">A quick look at the incident list</span></div>', unsafe_allow_html=True)
    preview = fires.copy().head(8)
    cols = [c for c in ["latitude","longitude","confidence","frp","acq_date","acq_time","satellite"] if c in preview.columns]
    st.dataframe(preview[cols], use_container_width=True, hide_index=True)

# ---------- Fire map ----------
elif page == "Fire map":
    st.markdown('<div class="section-head"><h2 style="margin:0">Explore fire detections</h2><span class="section-note">Geographic view</span></div>', unsafe_allow_html=True)
    chosen = st.selectbox("Choose a detection to inspect", range(len(fires)), format_func=lambda i: f"{i+1}. {fires.iloc[i]['latitude']:.3f}, {fires.iloc[i]['longitude']:.3f} · {str(fires.iloc[i].get('confidence','—'))} confidence")
    st.session_state["flare_selected"] = int(chosen)
    row = fires.iloc[int(chosen)]
    fmap = folium.Map(location=[float(row.latitude),float(row.longitude)], zoom_start=6, tiles="CartoDB dark_matter", control_scale=True)
    for i, item in fires.head(2500).iterrows():
        color = "#FF705A" if str(item.get("confidence","")).lower() in ("h","high") else "#F5A65B"
        folium.CircleMarker([item.latitude,item.longitude],radius=5,color=color,fill=True,fill_color=color,fill_opacity=.85,popup=f"{item.latitude:.4f}, {item.longitude:.4f}").add_to(fmap)
    st_folium(fmap, height=570, use_container_width=True, returned_objects=[])
    st.info(f"Selected detection: **{float(row.latitude):.4f}, {float(row.longitude):.4f}** · Confidence: **{safe_value(row,'confidence')}** · FRP: **{float(row.get('frp',0)):.1f} MW**")

# ---------- Monitoring ----------
elif page == "Monitoring":
    st.markdown('<div class="section-head"><h2 style="margin:0">Environmental context</h2><span class="section-note">Weather and local sensor preview</span></div>', unsafe_allow_html=True)
    left,right = st.columns(2, gap="large")
    current = weather.get("current", {}) if weather else {}
    with left:
        st.markdown('<div class="panel">', unsafe_allow_html=True)
        st.markdown("### Nearby weather")
        if current:
            p,q = st.columns(2)
            p.metric("Air temperature", f"{current.get('temperature_2m','—')} °C")
            q.metric("Relative humidity", f"{current.get('relative_humidity_2m','—')}%")
            p,q = st.columns(2)
            p.metric("Wind speed", f"{current.get('wind_speed_10m','—')} km/h")
            q.metric("Precipitation", f"{current.get('precipitation','—')} mm")
            st.caption(f"Weather time: {current.get('time','—')} · Open-Meteo")
        else:
            st.warning("Weather data is not available right now.")
        st.markdown('</div>', unsafe_allow_html=True)
    with right:
        st.markdown('<div class="panel">', unsafe_allow_html=True)
        st.markdown("### Local sensor preview")
        st.metric("Temperature input", f"{sensor_temp} °C")
        st.metric("Smoke / PM2.5-like input", f"{sensor_smoke} µg/m³")
        st.caption("These values are manually adjusted simulations. No physical sensor is connected in this version.")
        st.markdown('</div>', unsafe_allow_html=True)
    st.markdown("### How the evidence is combined")
    st.write("FlareSense brings together four evidence groups for a transparent review indicator. Each contribution is shown so users can understand what influenced the score.")
    score, label, components = assess_priority(selected, weather, sensor_temp, sensor_smoke)
    for name, value, maximum in components:
        st.markdown(f"**{name}** · {value}/{maximum}")
        st.progress(value / maximum if maximum else 0)
    st.caption("This is a demonstration heuristic only. It is not a trained AI model, fire forecast or emergency dispatch recommendation.")

# ---------- Alerts and data ----------
else:
    st.markdown('<div class="section-head"><h2 style="margin:0">Incident review</h2><span class="section-note">Filter, inspect and export observations</span></div>', unsafe_allow_html=True)
    f1,f2 = st.columns([1,1])
    with f1:
        confidence_filter = st.multiselect("Satellite confidence", sorted(fires["confidence"].astype(str).unique().tolist()), default=sorted(fires["confidence"].astype(str).unique().tolist()))
    with f2:
        min_frp = st.slider("Minimum FRP (MW)", 0.0, max(1.0, float(fires["frp"].max())), 0.0, 0.5)
    filtered = fires[ fires["confidence"].astype(str).isin(confidence_filter) & (fires["frp"] >= min_frp) ].copy()
    st.markdown(f"**{len(filtered):,}** observations match these filters.")
    show_cols = [c for c in ["latitude","longitude","confidence","frp","acq_date","acq_time","satellite","daynight"] if c in filtered.columns]
    st.dataframe(filtered[show_cols], use_container_width=True, hide_index=True, height=430)
    st.download_button("↓  Export filtered observations (CSV)", filtered.to_csv(index=False).encode("utf-8"), file_name="flaresense_incidents.csv", mime="text/csv")
    st.caption("Satellite detections are thermal anomalies and should be reviewed with local context. They do not represent confirmed fire boundaries.")

st.divider()
st.markdown('<div style="display:flex;justify-content:space-between;gap:20px;flex-wrap:wrap"><span class="small-muted">🔥 FlareSense · Multi-source wildfire monitoring prototype</span><span class="small-muted">NASA FIRMS · Open-Meteo · Simulated local sensor inputs</span></div>', unsafe_allow_html=True)
st.caption("For demonstration and research only. Not an operational emergency warning system. Satellite detections may include false positives and may miss fires due to cloud, canopy and satellite revisit limitations.")
