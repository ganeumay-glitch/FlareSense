import html
from io import StringIO
from datetime import datetime, timezone

import folium
import pandas as pd
import requests
import streamlit as st
from streamlit_folium import st_folium

st.set_page_config(page_title="FlareSense | Wildfire Intelligence", page_icon="🔥", layout="wide", initial_sidebar_state="expanded")

# ----------------------------- Brand / styling -----------------------------
BG = "#08130F"
PANEL = "#102019"
PANEL2 = "#14271F"
LINE = "#294333"
TEXT = "#F1F5F0"
MUTED = "#9AAEA2"
GREEN = "#A7D6A0"
ORANGE = "#FF9A52"
RED = "#FF6B57"

st.markdown(f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@500;600;700;800&display=swap');
:root {{ color-scheme: dark !important; }}
html, body, [data-testid="stAppViewContainer"], [data-testid="stApp"] {{ color-scheme: dark !important; background-color:{BG} !important; color:{TEXT} !important; }}
[data-testid="stAppViewContainer"] > .main {{ background:transparent !important; }}
[data-testid="stHeader"], [data-testid="stToolbar"] {{ background:rgba(8,19,15,.96) !important; color:{TEXT} !important; }}
[data-testid="stSidebar"], [data-testid="stSidebar"] > div {{ background:#0B1912 !important; color:{TEXT} !important; }}
[data-testid="stMetric"], [data-testid="stAlert"], [data-testid="stExpander"], [data-testid="stVerticalBlockBorderWrapper"] {{ background-color:{PANEL} !important; color:{TEXT} !important; }}
[data-baseweb="select"] > div, [data-baseweb="input"] > div, [data-baseweb="textarea"] > div {{ background-color:{PANEL2} !important; color:{TEXT} !important; border-color:{LINE} !important; }}
input, textarea {{ color:{TEXT} !important; background-color:{PANEL2} !important; }}
label, p, span, div {{ scrollbar-color:#45664B {BG}; }}
html, body, [class*="css"] {{ font-family:'DM Sans',sans-serif; }}
.stApp {{ background:radial-gradient(ellipse at 78% 0%,#183326 0%,{BG} 48%); color:{TEXT}; }}
[data-testid="stHeader"] {{ background:rgba(8,19,15,.88); }}
.block-container {{ max-width:1500px; padding-top:1.25rem; padding-bottom:2.5rem; }}
section[data-testid="stSidebar"] {{ background:#0B1912; border-right:1px solid #20372A; }}
section[data-testid="stSidebar"] .block-container {{ padding-top:1.5rem; }}
h1,h2,h3 {{ font-family:'Manrope',sans-serif!important; letter-spacing:-.035em; color:{TEXT}; }}
h1 {{ font-size:2.25rem!important; font-weight:800!important; }}
h2 {{ font-size:1.3rem!important; font-weight:750!important; }}
h3 {{ font-size:1rem!important; font-weight:700!important; }}
.brand {{ display:flex; align-items:center; gap:11px; margin-bottom:1.4rem; }}
.brand-mark {{ width:43px;height:43px;border-radius:14px;display:flex;align-items:center;justify-content:center;background:linear-gradient(145deg,#F9B36B,#F36B43);box-shadow:0 8px 26px #f36b4333;font-size:23px; }}
.brand-name {{ font-family:'Manrope',sans-serif;font-size:1.35rem;font-weight:800;letter-spacing:-.04em;color:{TEXT}; }}
.brand-sub {{ color:{MUTED};font-size:.68rem;margin-top:-3px;letter-spacing:.12em;text-transform:uppercase; }}
.hero {{ background:linear-gradient(115deg,#173526,#10251B 58%,#1B2A1D);border:1px solid #2C4A35;border-radius:22px;padding:25px 28px;margin-bottom:18px;position:relative;overflow:hidden; }}
.hero-kicker {{ color:#B9D9B3;text-transform:uppercase;font-size:.7rem;letter-spacing:.16em;font-weight:700; }}
.hero-title {{ font-family:'Manrope',sans-serif;font-size:2rem;font-weight:800;letter-spacing:-.05em;margin:7px 0 5px;color:#F5F8F2; }}
.hero-copy {{ color:#C2D1C4;max-width:760px;font-size:.94rem; }}
.pill {{ display:inline-block;padding:5px 10px;border:1px solid #3B6046;border-radius:99px;color:#C7E4C1;font-size:.7rem;font-weight:700;background:#183B29; }}
.metric {{ background:linear-gradient(145deg,#14271F,#102019);border:1px solid {LINE};border-radius:17px;padding:16px 17px;min-height:112px; }}
.metric-label {{ color:{MUTED};font-size:.73rem;font-weight:700;letter-spacing:.06em;text-transform:uppercase; }}
.metric-value {{ font-family:'Manrope',sans-serif;font-size:1.8rem;line-height:1.35;font-weight:800;color:{TEXT};margin-top:5px; }}
.metric-foot {{ color:#8DA895;font-size:.72rem;margin-top:2px; }}
.panel {{ background:{PANEL};border:1px solid {LINE};border-radius:18px;padding:17px 19px; }}
.muted {{ color:{MUTED};font-size:.82rem; }}
.section-head {{ display:flex;align-items:center;justify-content:space-between;gap:12px;margin:1.2rem 0 .65rem; }}
.stButton button,.stDownloadButton button {{ border-radius:11px;border:1px solid #45664B;background:#1D3A29;color:#EAF5E7;font-weight:700; }}
.stButton button:hover,.stDownloadButton button:hover {{ border-color:{GREEN};color:white;background:#254A32; }}
.stTextInput input,.stSelectbox div[data-baseweb="select"]>div {{ background:#102019;border-color:#35513D;border-radius:10px; }}
div[data-testid="stTabs"] button {{ color:#AFC2B2; }}
div[data-testid="stTabs"] button[aria-selected="true"] {{ color:#D8F0D0;border-bottom-color:{GREEN}; }}
div[data-testid="stDataFrame"] {{ border:1px solid {LINE};border-radius:13px;overflow:hidden; }}
hr {{ border-color:{LINE}; }} footer {{ visibility:hidden; }}
</style>
""", unsafe_allow_html=True)

FIRMS_URL = "https://firms.modaps.eosdis.nasa.gov/api/area/csv/{key}/{source}/world/1"
WEATHER_URL = "https://api.open-meteo.com/v1/forecast"

@st.cache_data(ttl=900, show_spinner=False)
def load_firms(key: str, source: str) -> pd.DataFrame:
    r = requests.get(FIRMS_URL.format(key=key, source=source), timeout=60)
    r.raise_for_status()
    df = pd.read_csv(StringIO(r.text))
    if df.empty:
        return df
    required = ["latitude", "longitude"]
    if any(c not in df.columns for c in required):
        raise ValueError("NASA FIRMS response did not include latitude and longitude columns.")
    for c in ["latitude", "longitude", "frp"]:
        if c in df.columns:
            df[c] = pd.to_numeric(df[c], errors="coerce")
    if "confidence" not in df.columns: df["confidence"] = "Unknown"
    if "frp" not in df.columns: df["frp"] = 0.0
    return df.dropna(subset=required).reset_index(drop=True)

@st.cache_data(ttl=1800, show_spinner=False)
def load_weather(lat: float, lon: float) -> dict:
    params = {"latitude": lat, "longitude": lon,
              "current": "temperature_2m,relative_humidity_2m,precipitation,wind_speed_10m,wind_direction_10m",
              "timezone": "auto"}
    r = requests.get(WEATHER_URL, params=params, timeout=25)
    r.raise_for_status()
    return r.json()

def demo_data():
    return pd.DataFrame([
        {"latitude":-2.55,"longitude":118.20,"confidence":"high","frp":18.6,"acq_date":"Demo","acq_time":"—","satellite":"Demo VIIRS","daynight":"D"},
        {"latitude":-3.72,"longitude":102.45,"confidence":"nominal","frp":8.4,"acq_date":"Demo","acq_time":"—","satellite":"Demo VIIRS","daynight":"D"},
        {"latitude":-1.18,"longitude":121.10,"confidence":"high","frp":24.1,"acq_date":"Demo","acq_time":"—","satellite":"Demo VIIRS","daynight":"N"},
        {"latitude":-0.82,"longitude":113.65,"confidence":"low","frp":3.2,"acq_date":"Demo","acq_time":"—","satellite":"Demo VIIRS","daynight":"D"},
        {"latitude":1.35,"longitude":110.55,"confidence":"nominal","frp":11.7,"acq_date":"Demo","acq_time":"—","satellite":"Demo VIIRS","daynight":"D"},
        {"latitude":-4.25,"longitude":116.80,"confidence":"high","frp":31.5,"acq_date":"Demo","acq_time":"—","satellite":"Demo VIIRS","daynight":"N"},
    ])

def conf_points(v):
    x = str(v).strip().lower()
    return 25 if x in ("h", "high") else 15 if x in ("n", "nominal") else 5

def priority(row, weather, sensor_temp, sensor_smoke):
    conf = conf_points(row.get("confidence", ""))
    frp = max(float(row.get("frp", 0) or 0), 0)
    thermal = min(25, int(frp * 2))
    cur = weather.get("current", {}) if weather else {}
    temp, hum, wind = cur.get("temperature_2m"), cur.get("relative_humidity_2m"), cur.get("wind_speed_10m")
    wx = (8 if temp is not None and temp >= 30 else 0) + (9 if hum is not None and hum <= 35 else 0) + (8 if wind is not None and wind >= 20 else 0)
    sx = (12 if sensor_temp >= 45 else 7 if sensor_temp >= 35 else 0) + (13 if sensor_smoke >= 150 else 7 if sensor_smoke >= 75 else 0)
    score = min(100, conf + thermal + wx + sx)
    label = "High review priority" if score >= 70 else "Moderate review priority" if score >= 40 else "Lower review priority"
    return score, label, [("Satellite confidence",conf,25),("Thermal signal (FRP)",thermal,25),("Weather context",wx,25),("Simulated sensor input",sx,25)]

def safe(v, default="—"):
    return default if pd.isna(v) else str(v)

def metric(label, value, foot, accent=GREEN):
    st.markdown(f'<div class="metric"><div class="metric-label">{label}</div><div class="metric-value" style="color:{accent}">{value}</div><div class="metric-foot">{foot}</div></div>', unsafe_allow_html=True)

# -------------------------------- Sidebar -----------------------------------
with st.sidebar:
    st.markdown('<div class="brand"><div class="brand-mark">🔥</div><div><div class="brand-name">FlareSense</div><div class="brand-sub">Wildfire intelligence</div></div></div>', unsafe_allow_html=True)
    page = st.radio("WORKSPACE", ["Overview", "Fire map", "Monitoring", "Alerts & data"], label_visibility="visible")
    st.divider()
    mode = st.radio("DATA SOURCE", ["Demo preview", "NASA live data"], help="Demo records are illustrative. Live data requires a free NASA FIRMS MAP_KEY.")
    map_key = ""
    source = "VIIRS_SNPP_NRT"
    if mode == "NASA live data":
        map_key = st.text_input("NASA FIRMS MAP_KEY", type="password", help="Your key is used for this session. Do not share it publicly.")
        source = st.selectbox("Satellite feed", ["VIIRS_SNPP_NRT", "VIIRS_NOAA20_NRT", "VIIRS_NOAA21_NRT", "MODIS_NRT"])
        if st.button("Refresh satellite data", use_container_width=True):
            load_firms.clear()
            st.rerun()
    st.divider()
    st.markdown("**LOCAL SENSOR SIMULATOR**")
    sensor_temp = st.slider("Temperature input (°C)", 15, 70, 32)
    sensor_smoke = st.slider("Smoke / PM-like input (µg/m³)", 0, 300, 35)
    st.caption("Simulated inputs for demonstration. No physical sensor is connected.")
    st.divider()
    st.caption("FlareSense · Research prototype")

# -------------------------------- Data load ---------------------------------
if mode == "Demo preview":
    fires = demo_data()
    data_label = "DEMO DATA"
else:
    if not map_key.strip():
        st.warning("Enter your NASA FIRMS MAP_KEY in the sidebar, or switch to Demo preview to explore the application.")
        st.stop()
    try:
        with st.spinner("Retrieving recent satellite observations…"):
            fires = load_firms(map_key.strip(), source)
        data_label = "NASA FIRMS LIVE"
    except Exception as e:
        st.error(f"Could not retrieve NASA FIRMS data: {e}")
        st.info("Check your MAP_KEY and internet connection, or use Demo preview.")
        st.stop()

if fires.empty:
    st.info("No observations were returned for this data window.")
    st.stop()

# Filters used throughout app
fires = fires.copy()
fires["frp"] = pd.to_numeric(fires["frp"], errors="coerce").fillna(0)
if "confidence" not in fires: fires["confidence"] = "Unknown"
with st.sidebar:
    st.markdown("**QUICK FILTERS**")
    conf_values = sorted(fires["confidence"].astype(str).unique().tolist())
    selected_conf = st.multiselect("Confidence", conf_values, default=conf_values)
    min_frp = st.slider("Minimum FRP (MW)", 0.0, max(1.0, float(fires["frp"].max())), 0.0, 0.5)
filtered = fires[fires["confidence"].astype(str).isin(selected_conf) & (fires["frp"] >= min_frp)].copy()
if filtered.empty:
    st.warning("No detections match your filters. Adjust the confidence or FRP filters in the sidebar.")
    st.stop()

selected_index = st.session_state.get("flare_selected", 0)
selected_index = min(max(int(selected_index), 0), len(filtered)-1)
selected = filtered.iloc[selected_index]
lat, lon = float(selected.latitude), float(selected.longitude)
weather, weather_error = {}, None
try:
    weather = load_weather(lat, lon)
except Exception as e:
    weather_error = str(e)
score, score_label, score_parts = priority(selected, weather, sensor_temp, sensor_smoke)
current = weather.get("current", {}) if weather else {}

# -------------------------------- Header ------------------------------------
st.markdown(f'''<div class="hero"><div class="hero-kicker">{data_label} &nbsp;·&nbsp; MULTI-SOURCE MONITORING</div><div class="hero-title">See the signal. Understand the risk.</div><div class="hero-copy">FlareSense brings satellite fire detections, surrounding weather and local sensor inputs into one clear workspace to support early review of potential wildfire activity.</div></div>''', unsafe_allow_html=True)
if mode == "Demo preview":
    st.caption("Demo preview: satellite detections are illustrative. Weather is fetched for the selected example coordinates; local sensor values are simulated.")
else:
    st.caption(f"NASA FIRMS · {source} · recent global one-day feed. Thermal anomalies are not confirmed wildfire perimeters.")

# -------------------------------- Overview ----------------------------------
if page == "Overview":
    st.markdown('<div class="section-head"><h2>Situation overview</h2><span class="muted">A concise snapshot of the selected data feed</span></div>', unsafe_allow_html=True)
    high = int(filtered["confidence"].astype(str).str.lower().isin(["h","high"]).sum())
    avg_frp = float(filtered["frp"].mean())
    a,b,c,d = st.columns(4, gap="medium")
    with a: metric("Detections", f"{len(filtered):,}", "Matching current filters")
    with b: metric("High confidence", f"{high:,}", "Satellite confidence label", ORANGE)
    with c: metric("Average FRP", f"{avg_frp:.1f} MW", "Fire radiative power", ORANGE)
    with d: metric("Review score", f"{score}/100", score_label, RED if score >= 70 else GREEN)

    left,right = st.columns([1.6,1], gap="large")
    with left:
        st.markdown('<div class="section-head"><h2>Global fire activity</h2><span class="muted">Select a marker for details</span></div>', unsafe_allow_html=True)
        center = [4,115] if len(filtered) > 20 else [lat,lon]
        fmap = folium.Map(location=center, zoom_start=4 if len(filtered)>20 else 5, tiles="CartoDB dark_matter", control_scale=True)
        for i,row in filtered.head(2500).iterrows():
            conf = str(row.get("confidence","unknown")).lower()
            color = RED if conf in ("h","high") else ORANGE if conf in ("n","nominal") else GREEN
            frp = float(row.get("frp",0) or 0)
            tip = f"Detection {i+1} · {conf} · {frp:.1f} MW"
            folium.CircleMarker([float(row.latitude),float(row.longitude)], radius=5 if frp>=10 else 3.5, color=color, fill=True, fill_color=color, fill_opacity=.88, weight=1, tooltip=tip).add_to(fmap)
        st_folium(fmap, height=440, use_container_width=True, returned_objects=[])
        st.caption(f"Displaying up to {min(len(filtered),2500):,} map markers. Total matching records: {len(filtered):,}.")
    with right:
        st.markdown('<div class="section-head"><h2>Selected detection</h2></div>', unsafe_allow_html=True)
        st.markdown('<div class="panel">', unsafe_allow_html=True)
        st.markdown(f"**{lat:.4f}°, {lon:.4f}°**")
        x,y = st.columns(2)
        x.metric("Confidence", safe(selected.get("confidence")))
        y.metric("FRP", f"{float(selected.get('frp',0)):.1f} MW")
        st.divider()
        st.markdown("**Nearby weather context**")
        if current:
            x,y,z = st.columns(3)
            x.metric("Temp", f"{current.get('temperature_2m','—')}°C")
            y.metric("Humidity", f"{current.get('relative_humidity_2m','—')}%")
            z.metric("Wind", f"{current.get('wind_speed_10m','—')} km/h")
        else:
            st.caption("Weather context is unavailable at the moment.")
        st.markdown('</div>', unsafe_allow_html=True)
        st.markdown("**Evidence review indicator**")
        st.progress(score)
        st.markdown(f"<span class='pill'>{html.escape(score_label)}</span>", unsafe_allow_html=True)
        st.caption("Illustrative rule-based score, not a probability or official warning.")

    st.markdown('<div class="section-head"><h2>Recent observations</h2><span class="muted">First 10 matching records</span></div>', unsafe_allow_html=True)
    cols = [c for c in ["latitude","longitude","confidence","frp","acq_date","acq_time","satellite"] if c in filtered.columns]
    st.dataframe(filtered[cols].head(10), use_container_width=True, hide_index=True)

# -------------------------------- Fire map ----------------------------------
elif page == "Fire map":
    st.markdown("## Explore detections")
    search = st.text_input("Find by coordinates or confidence", placeholder="e.g. high, -2.5 or 118.2")
    view = filtered.copy()
    if search.strip():
        q = search.strip().lower()
        mask = view.astype(str).apply(lambda col: col.str.lower().str.contains(q, na=False)).any(axis=1)
        view = view[mask]
    if view.empty:
        st.info("No detections match that search.")
    else:
        options = list(view.index)
        chosen_idx = st.selectbox("Choose a detection", options, format_func=lambda i: f"{i+1}. {view.loc[i,'latitude']:.3f}, {view.loc[i,'longitude']:.3f} · {safe(view.loc[i,'confidence'])} confidence")
        row = view.loc[chosen_idx]
        fmap = folium.Map(location=[float(row.latitude),float(row.longitude)], zoom_start=6, tiles="CartoDB dark_matter", control_scale=True)
        for _,item in view.head(2500).iterrows():
            color = RED if str(item.get("confidence","")).lower() in ("h","high") else ORANGE
            folium.CircleMarker([float(item.latitude),float(item.longitude)],radius=5,color=color,fill=True,fill_color=color,fill_opacity=.85,tooltip=f"{safe(item.get('confidence'))} · {float(item.get('frp',0)):.1f} MW").add_to(fmap)
        folium.Marker([float(row.latitude),float(row.longitude)],tooltip="Selected detection",icon=folium.Icon(color="orange",icon="fire",prefix="fa")).add_to(fmap)
        st_folium(fmap, height=560, use_container_width=True, returned_objects=[])
        st.info(f"Selected: {float(row.latitude):.4f}, {float(row.longitude):.4f} · Confidence: {safe(row.get('confidence'))} · FRP: {float(row.get('frp',0)):.1f} MW")

# -------------------------------- Monitoring --------------------------------
elif page == "Monitoring":
    st.markdown("## Environmental monitoring")
    left,right = st.columns(2, gap="large")
    with left:
        st.markdown('<div class="panel">', unsafe_allow_html=True)
        st.markdown("### Weather near selected detection")
        if current:
            p,q = st.columns(2)
            p.metric("Air temperature", f"{current.get('temperature_2m','—')} °C")
            q.metric("Relative humidity", f"{current.get('relative_humidity_2m','—')}%")
            p,q = st.columns(2)
            p.metric("Wind speed", f"{current.get('wind_speed_10m','—')} km/h")
            q.metric("Precipitation", f"{current.get('precipitation','—')} mm")
            st.caption(f"Weather timestamp: {current.get('time','—')} · Open-Meteo")
        else:
            st.warning("Weather data is temporarily unavailable.")
        st.markdown('</div>', unsafe_allow_html=True)
    with right:
        st.markdown('<div class="panel">', unsafe_allow_html=True)
        st.markdown("### Local sensor simulator")
        p,q = st.columns(2)
        p.metric("Temperature input", f"{sensor_temp} °C")
        q.metric("Smoke-like input", f"{sensor_smoke} µg/m³")
        st.caption("These values are manually adjusted simulated inputs. No physical sensor is connected.")
        st.markdown('</div>', unsafe_allow_html=True)
    st.markdown("### What contributes to the review score?")
    st.write("The indicator combines four transparent evidence groups. It helps explain why an observation may deserve closer review; it does not predict whether a fire will occur.")
    for name,value,maximum in score_parts:
        st.markdown(f"**{name}** · {value}/{maximum}")
        st.progress(value/maximum if maximum else 0)
    st.caption("The rule-based indicator is illustrative and has not been calibrated or validated as a wildfire risk model.")

# -------------------------------- Alerts / data -----------------------------
else:
    st.markdown("## Incident review & data export")
    st.write("Review the filtered satellite observations and export a copy for further analysis.")
    st.markdown(f"### {len(filtered):,} matching observations")
    display_cols = [c for c in ["latitude","longitude","confidence","frp","acq_date","acq_time","satellite","daynight"] if c in filtered.columns]
    st.dataframe(filtered[display_cols], use_container_width=True, hide_index=True, height=450)
    csv = filtered.to_csv(index=False).encode("utf-8")
    st.download_button("Download filtered observations (CSV)", csv, file_name="flaresense_observations.csv", mime="text/csv")
    st.markdown("### Priority distribution")
    distribution = filtered["confidence"].astype(str).value_counts().rename_axis("Confidence").reset_index(name="Observations")
    st.bar_chart(distribution.set_index("Confidence"))
    st.caption("NASA satellite detections are thermal anomalies, not confirmed fire boundaries. Validate with local authorities and other evidence.")

st.divider()
st.markdown('<div style="display:flex;justify-content:space-between;gap:16px;flex-wrap:wrap"><span class="muted">🔥 FlareSense · Multi-source wildfire monitoring prototype</span><span class="muted">NASA FIRMS · Open-Meteo · Simulated sensor inputs</span></div>', unsafe_allow_html=True)
st.caption("For demonstration and research only. Not an operational emergency warning system. Satellite observations can include false positives and may miss fires because of cloud, canopy and satellite revisit limitations.")
