from io import StringIO
from datetime import datetime
import html

import folium
import pandas as pd
import requests
import streamlit as st
from streamlit_folium import st_folium

st.set_page_config(page_title="FlareSense | Wildfire Intelligence", page_icon="🔥", layout="wide")

# ------------------------------ Theme ---------------------------------------
BG, PANEL, PANEL2 = "#08130F", "#102019", "#14271F"
LINE, TEXT, MUTED = "#294333", "#F1F5F0", "#9AAEA2"
GREEN, ORANGE, RED = "#A7D6A0", "#FF9A52", "#FF6B57"

st.markdown(f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@500;600;700;800&display=swap');
:root {{ color-scheme: dark; }}
html, body, [data-testid="stAppViewContainer"], [data-testid="stApp"] {{ background:{BG}!important; color:{TEXT}!important; color-scheme:dark; }}
[data-testid="stHeader"], [data-testid="stToolbar"] {{ background:{BG}!important; }}
[data-testid="stSidebar"], [data-testid="stSidebar"] > div {{ background:#0B1912!important; color:{TEXT}!important; }}
.block-container {{ max-width:1500px; padding-top:1.2rem; padding-bottom:2rem; }}
html, body, [class*="css"] {{ font-family:'DM Sans',sans-serif; }}
h1,h2,h3 {{ font-family:'Manrope',sans-serif!important; color:{TEXT}!important; letter-spacing:-.03em; }}
h1 {{ font-size:2.15rem!important; font-weight:800!important; }}
[data-testid="stMetric"], [data-testid="stExpander"], [data-testid="stAlert"] {{ background:{PANEL}!important; border:1px solid {LINE}; border-radius:14px; }}
[data-baseweb="select"] > div, [data-baseweb="input"] > div, [data-baseweb="textarea"] > div {{ background:{PANEL2}!important; color:{TEXT}!important; border-color:{LINE}!important; }}
input, textarea {{ color:{TEXT}!important; }}
.stButton button,.stDownloadButton button {{ background:#1D3A29!important; color:#EAF5E7!important; border:1px solid #45664B!important; border-radius:10px!important; font-weight:700!important; }}
.stButton button:hover,.stDownloadButton button:hover {{ background:#254A32!important; border-color:{GREEN}!important; }}
.hero {{ background:linear-gradient(115deg,#173526,#10251B 60%,#1B2A1D);border:1px solid #2C4A35;border-radius:20px;padding:24px 27px;margin-bottom:18px; }}
.kicker {{ color:#B9D9B3;text-transform:uppercase;font-size:.7rem;letter-spacing:.15em;font-weight:700; }}
.hero-title {{ font-family:'Manrope',sans-serif;font-size:2rem;font-weight:800;margin:7px 0 4px;color:#F5F8F2; }}
.hero-copy {{ color:#C2D1C4;max-width:800px;font-size:.92rem; }}
.brand {{ display:flex;align-items:center;gap:10px;margin-bottom:1.2rem; }}
.brand-icon {{ width:42px;height:42px;border-radius:13px;display:flex;align-items:center;justify-content:center;background:linear-gradient(145deg,#F9B36B,#F36B43);font-size:22px; }}
.brand-name {{ font-family:'Manrope',sans-serif;font-size:1.35rem;font-weight:800;color:{TEXT}; }}
.brand-sub {{ color:{MUTED};font-size:.65rem;letter-spacing:.12em;text-transform:uppercase; }}
.small-muted {{ color:{MUTED};font-size:.8rem; }}
.pill {{ display:inline-block;padding:5px 10px;border:1px solid #3B6046;border-radius:99px;color:#C7E4C1;font-size:.7rem;font-weight:700;background:#183B29; }}
hr {{ border-color:{LINE}; }}
footer {{ visibility:hidden; }}
</style>
""", unsafe_allow_html=True)

FIRMS_URL = "https://firms.modaps.eosdis.nasa.gov/api/area/csv/{key}/{source}/world/1"
WEATHER_URL = "https://api.open-meteo.com/v1/forecast"

@st.cache_data(ttl=900, show_spinner=False)
def get_firms(key: str, source: str) -> pd.DataFrame:
    response = requests.get(FIRMS_URL.format(key=key, source=source), timeout=45)
    response.raise_for_status()
    frame = pd.read_csv(StringIO(response.text))
    if frame.empty:
        return frame
    if not {"latitude", "longitude"}.issubset(frame.columns):
        raise ValueError("The NASA response did not contain latitude and longitude fields.")
    for col in ["latitude", "longitude", "frp"]:
        if col in frame:
            frame[col] = pd.to_numeric(frame[col], errors="coerce")
    if "frp" not in frame:
        frame["frp"] = 0.0
    if "confidence" not in frame:
        frame["confidence"] = "Unknown"
    return frame.dropna(subset=["latitude", "longitude"]).reset_index(drop=True)

@st.cache_data(ttl=1200, show_spinner=False)
def get_weather(lat: float, lon: float) -> dict:
    params = {
        "latitude": lat, "longitude": lon,
        "current": "temperature_2m,relative_humidity_2m,precipitation,wind_speed_10m,wind_direction_10m",
        "timezone": "auto"
    }
    response = requests.get(WEATHER_URL, params=params, timeout=20)
    response.raise_for_status()
    return response.json()

def demo_fires() -> pd.DataFrame:
    return pd.DataFrame([
        {"latitude":-2.55,"longitude":118.20,"confidence":"high","frp":18.6,"acq_date":"DEMO","acq_time":"—","satellite":"Demo VIIRS","daynight":"D"},
        {"latitude":-3.72,"longitude":102.45,"confidence":"nominal","frp":8.4,"acq_date":"DEMO","acq_time":"—","satellite":"Demo VIIRS","daynight":"D"},
        {"latitude":-1.18,"longitude":121.10,"confidence":"high","frp":24.1,"acq_date":"DEMO","acq_time":"—","satellite":"Demo VIIRS","daynight":"N"},
        {"latitude":-0.82,"longitude":113.65,"confidence":"low","frp":3.2,"acq_date":"DEMO","acq_time":"—","satellite":"Demo VIIRS","daynight":"D"},
        {"latitude":1.35,"longitude":110.55,"confidence":"nominal","frp":11.7,"acq_date":"DEMO","acq_time":"—","satellite":"Demo VIIRS","daynight":"D"},
        {"latitude":-4.25,"longitude":116.80,"confidence":"high","frp":31.5,"acq_date":"DEMO","acq_time":"—","satellite":"Demo VIIRS","daynight":"N"},
    ])

def confidence_points(value) -> int:
    value = str(value).strip().lower()
    return 25 if value in ("h", "high") else 15 if value in ("n", "nominal") else 5

def score_detection(row, weather: dict, sensor_temp: int, sensor_smoke: int):
    """Illustrative review-priority indicator; not a probability or forecast."""
    conf = confidence_points(row.get("confidence", ""))
    frp = max(0.0, float(row.get("frp", 0) or 0))
    thermal = min(25, round(frp * 1.5))
    current = weather.get("current", {}) if weather else {}
    temp = current.get("temperature_2m")
    humidity = current.get("relative_humidity_2m")
    wind = current.get("wind_speed_10m")
    weather_points = (8 if temp is not None and temp >= 30 else 0) + (9 if humidity is not None and humidity <= 35 else 0) + (8 if wind is not None and wind >= 20 else 0)
    sensor_points = (12 if sensor_temp >= 45 else 6 if sensor_temp >= 35 else 0) + (13 if sensor_smoke >= 150 else 6 if sensor_smoke >= 75 else 0)
    total = min(100, conf + thermal + weather_points + sensor_points)
    label = "High review priority" if total >= 70 else "Moderate review priority" if total >= 40 else "Lower review priority"
    parts = [("Satellite confidence", conf, 25), ("Thermal signal (FRP)", thermal, 25), ("Weather context", weather_points, 25), ("Simulated sensor scenario", sensor_points, 25)]
    return total, label, parts

def safe(value, fallback="—"):
    return fallback if pd.isna(value) else str(value)

def map_color(confidence):
    value = str(confidence).lower()
    return RED if value in ("h", "high") else ORANGE if value in ("n", "nominal") else GREEN

# ------------------------------ Sidebar -------------------------------------
with st.sidebar:
    st.markdown('<div class="brand"><div class="brand-icon">🔥</div><div><div class="brand-name">FlareSense</div><div class="brand-sub">Wildfire intelligence</div></div></div>', unsafe_allow_html=True)
    page = st.radio("NAVIGATION", ["Overview", "Fire map", "Monitoring", "Incident review"])
    st.divider()
    mode = st.radio("DATA MODE", ["Demo preview", "NASA live data"], help="Demo records are illustrative. Live data requires a NASA FIRMS MAP_KEY.")
    map_key, source = "", "VIIRS_SNPP_NRT"
    if mode == "NASA live data":
        map_key = st.text_input("NASA FIRMS MAP_KEY", type="password", help="Do not publish your key in GitHub or screenshots.")
        source = st.selectbox("Satellite feed", ["VIIRS_SNPP_NRT", "VIIRS_NOAA20_NRT", "VIIRS_NOAA21_NRT", "MODIS_NRT"])
        if st.button("Refresh satellite observations", use_container_width=True):
            get_firms.clear()
            st.rerun()
    st.divider()
    st.markdown("**DEMO SENSOR INPUTS**")
    sensor_temp = st.slider("Temperature (°C)", 15, 70, 32)
    sensor_smoke = st.slider("Smoke-like reading (µg/m³)", 0, 300, 35)
    st.caption("Simulated scenario only. No physical sensor is connected.")
    st.divider()
    st.caption("FlareSense · Research prototype")

# ------------------------------ Load data -----------------------------------
if mode == "Demo preview":
    raw_fires = demo_fires()
    data_label = "ILLUSTRATIVE DEMO DATA"
else:
    if not map_key.strip():
        st.warning("Enter your NASA FIRMS MAP_KEY in the sidebar, or select Demo preview.")
        st.stop()
    try:
        with st.spinner("Loading recent NASA FIRMS observations…"):
            raw_fires = get_firms(map_key.strip(), source)
        data_label = f"NASA FIRMS · {source}"
    except Exception as exc:
        st.error(f"NASA FIRMS could not be loaded: {exc}")
        st.info("Check the MAP_KEY, selected feed and internet connection. Demo preview remains available.")
        st.stop()

if raw_fires.empty:
    st.info("No observations were returned for this feed and time window.")
    st.stop()

fires = raw_fires.copy()
fires["frp"] = pd.to_numeric(fires["frp"], errors="coerce").fillna(0)
fires["confidence"] = fires["confidence"].fillna("Unknown").astype(str)
fires["latitude"] = pd.to_numeric(fires["latitude"], errors="coerce")
fires["longitude"] = pd.to_numeric(fires["longitude"], errors="coerce")
fires = fires.dropna(subset=["latitude", "longitude"])

# Stable row identifiers for selecting the same observation across views.
fires = fires.reset_index(drop=True)
fires["detection_id"] = fires.index + 1

with st.sidebar:
    st.markdown("**FILTER OBSERVATIONS**")
    conf_options = sorted(fires["confidence"].unique().tolist())
    chosen_conf = st.multiselect("Satellite confidence", conf_options, default=conf_options)
    max_frp = max(1.0, float(fires["frp"].max()))
    frp_floor = st.slider("Minimum FRP (MW)", 0.0, max_frp, 0.0, 0.5)

filtered = fires[fires["confidence"].isin(chosen_conf) & (fires["frp"] >= frp_floor)].copy()
if filtered.empty:
    st.warning("No observations match these filters. Adjust the filters in the sidebar.")
    st.stop()

# ------------------------------ Header --------------------------------------
st.markdown(f'''<div class="hero"><div class="kicker">{html.escape(data_label)} · MULTI-SOURCE MONITORING</div><div class="hero-title">See the signal. Understand the risk.</div><div class="hero-copy">A single workspace for reviewing satellite thermal anomalies alongside local weather context and clearly labelled simulated sensor scenarios.</div></div>''', unsafe_allow_html=True)
if mode == "Demo preview":
    st.caption("Demo mode: hotspot records are illustrative. Weather is fetched for the selected example location; sensor inputs are simulated.")
else:
    st.caption("NASA FIRMS observations are satellite-detected thermal anomalies, not confirmed wildfire perimeters or proof that a fire is currently active.")

# ------------------------------ Selection -----------------------------------
ids = filtered["detection_id"].tolist()
if "selected_detection_id" not in st.session_state or st.session_state.selected_detection_id not in ids:
    st.session_state.selected_detection_id = ids[0]
selected_id = st.selectbox(
    "Selected detection",
    ids,
    index=ids.index(st.session_state.selected_detection_id),
    format_func=lambda i: (lambda r: f"#{i} · {r.latitude:.3f}, {r.longitude:.3f} · {r.confidence} · {r.frp:.1f} MW")(filtered.loc[filtered.detection_id == i].iloc[0]),
    key="detection_picker"
)
st.session_state.selected_detection_id = selected_id
selected = filtered.loc[filtered.detection_id == selected_id].iloc[0]
lat, lon = float(selected.latitude), float(selected.longitude)

weather, weather_error = {}, None
try:
    weather = get_weather(round(lat, 3), round(lon, 3))
except Exception as exc:
    weather_error = str(exc)
current = weather.get("current", {}) if weather else {}
score, score_label, score_parts = score_detection(selected, weather, sensor_temp, sensor_smoke)

# Calculate simple satellite-only triage labels for the whole filtered list.
def satellite_triage(row):
    base = confidence_points(row.confidence) + min(25, round(max(0, float(row.frp)) * 1.5))
    return "Review first" if base >= 40 else "Review" if base >= 25 else "Routine"
filtered["satellite_triage"] = filtered.apply(satellite_triage, axis=1)

# ------------------------------ Overview ------------------------------------
if page == "Overview":
    st.subheader("Situation overview")
    high_conf = int(filtered.confidence.str.lower().isin(["h", "high"]).sum())
    high_frp = int((filtered.frp >= 20).sum())
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Satellite detections", f"{len(filtered):,}", "After current filters")
    c2.metric("High-confidence labels", f"{high_conf:,}", "NASA confidence category")
    c3.metric("High FRP observations", f"{high_frp:,}", "FRP ≥ 20 MW")
    c4.metric("Selected review score", f"{score}/100", score_label)

    left, right = st.columns([1.55, 1], gap="large")
    with left:
        st.markdown("### Global fire activity")
        center = [4, 115] if len(filtered) > 30 else [lat, lon]
        fmap = folium.Map(location=center, zoom_start=3 if len(filtered) > 30 else 5, tiles="https://server.arcgisonline.com/ArcGIS/rest/services/World_Street_Map/MapServer/tile/{z}/{y}/{x}", attr="Tiles © Esri", control_scale=True)
        for row in filtered.head(3000).itertuples():
            color = map_color(row.confidence)
            folium.CircleMarker([row.latitude, row.longitude], radius=5 if row.frp >= 10 else 3.5, color=color, fill=True, fill_color=color, fill_opacity=.88, weight=1, tooltip=f"#{row.detection_id} · {row.confidence} · {row.frp:.1f} MW").add_to(fmap)
        folium.Marker([lat, lon], tooltip="Selected observation", icon=folium.Icon(color="orange", icon="fire", prefix="fa")).add_to(fmap)
        st_folium(fmap, height=430, use_container_width=True, returned_objects=[])
        st.caption(f"Showing up to {min(len(filtered), 3000):,} markers from {len(filtered):,} matching observations.")
    with right:
        st.markdown("### Selected observation")
        st.markdown(f"**Coordinates**  \n{lat:.4f}°, {lon:.4f}°")
        a, b = st.columns(2)
        a.metric("Confidence", safe(selected.confidence))
        b.metric("Fire radiative power", f"{float(selected.frp):.1f} MW")
        st.markdown("### Nearby weather")
        if current:
            a, b, c = st.columns(3)
            a.metric("Temperature", f"{current.get('temperature_2m', '—')}°C")
            b.metric("Humidity", f"{current.get('relative_humidity_2m', '—')}%")
            c.metric("Wind", f"{current.get('wind_speed_10m', '—')} km/h")
            st.caption(f"Open-Meteo current conditions · {current.get('time', 'time unavailable')}")
        else:
            st.warning("Weather context is currently unavailable.")
        st.markdown("### Evidence review indicator")
        st.progress(score)
        st.markdown(f"<span class='pill'>{html.escape(score_label)}</span>", unsafe_allow_html=True)
        st.caption("Illustrative score for reviewing this selected observation. It is not a fire probability, forecast or official warning.")

    st.markdown("### Observations to review")
    review = filtered.sort_values(["frp"], ascending=False).head(10)
    cols = [c for c in ["detection_id", "latitude", "longitude", "confidence", "frp", "acq_date", "acq_time", "satellite"] if c in review]
    st.dataframe(review[cols], use_container_width=True, hide_index=True)

# ------------------------------ Fire map ------------------------------------
elif page == "Fire map":
    st.subheader("Explore satellite detections")
    query = st.text_input("Search visible observations", placeholder="Search confidence, date, coordinates or satellite")
    view = filtered.copy()
    if query.strip():
        mask = view.astype(str).apply(lambda col: col.str.contains(query.strip(), case=False, na=False)).any(axis=1)
        view = view[mask]
    if view.empty:
        st.info("No detections match your search.")
    else:
        map_center = [lat, lon]
        fmap = folium.Map(location=map_center, zoom_start=5, tiles="https://server.arcgisonline.com/ArcGIS/rest/services/World_Street_Map/MapServer/tile/{z}/{y}/{x}", attr="Tiles © Esri", control_scale=True)
        for row in view.head(4000).itertuples():
            folium.CircleMarker([row.latitude, row.longitude], radius=5 if row.frp >= 10 else 3, color=map_color(row.confidence), fill=True, fill_color=map_color(row.confidence), fill_opacity=.85, tooltip=f"#{row.detection_id} · {row.confidence} · {row.frp:.1f} MW").add_to(fmap)
        folium.Marker(map_center, tooltip="Currently selected", icon=folium.Icon(color="orange", icon="fire", prefix="fa")).add_to(fmap)
        st_folium(fmap, height=560, use_container_width=True, returned_objects=[])
        st.caption(f"{len(view):,} observations match the current search and filters. Select a detection using the selector above to inspect it.")

# ------------------------------ Monitoring ----------------------------------
elif page == "Monitoring":
    st.subheader("Environmental monitoring")
    st.markdown(f"**Selected location:** {lat:.4f}°, {lon:.4f}°")
    left, right = st.columns(2, gap="large")
    with left:
        st.markdown("### Weather context · Open-Meteo")
        if current:
            a, b = st.columns(2)
            a.metric("Air temperature", f"{current.get('temperature_2m', '—')} °C")
            b.metric("Relative humidity", f"{current.get('relative_humidity_2m', '—')}%")
            a, b = st.columns(2)
            a.metric("Wind speed", f"{current.get('wind_speed_10m', '—')} km/h")
            b.metric("Precipitation", f"{current.get('precipitation', '—')} mm")
            st.caption(f"Weather timestamp: {current.get('time', '—')} · Weather is contextual information, not proof of fire.")
        else:
            st.warning(f"Weather data unavailable. {weather_error or ''}")
    with right:
        st.markdown("### Ground sensor scenario")
        a, b = st.columns(2)
        a.metric("Temperature input", f"{sensor_temp} °C")
        b.metric("Smoke-like input", f"{sensor_smoke} µg/m³")
        st.info("These are manually adjusted simulated inputs. They are not measurements from a deployed sensor network.")
    st.markdown("### How the selected review score is formed")
    st.write("The score adds four transparent evidence groups for demonstration. It helps explain why an observation may deserve closer review; it does not estimate the probability of a wildfire.")
    for label, value, maximum in score_parts:
        st.markdown(f"**{label}** · {value}/{maximum}")
        st.progress(value / maximum if maximum else 0)

# ------------------------------ Incident review -----------------------------
else:
    st.subheader("Incident review & export")
    st.write("This register contains satellite observations for review. A satellite detection is not automatically a confirmed incident.")
    triage_filter = st.multiselect("Triage category", ["Review first", "Review", "Routine"], default=["Review first", "Review", "Routine"])
    review = filtered[filtered.satellite_triage.isin(triage_filter)].copy()
    st.metric("Observations in register", f"{len(review):,}")
    columns = [c for c in ["detection_id", "satellite_triage", "latitude", "longitude", "confidence", "frp", "acq_date", "acq_time", "satellite", "daynight"] if c in review]
    st.dataframe(review[columns], use_container_width=True, hide_index=True, height=430)
    st.download_button("Download filtered observation register (CSV)", review.to_csv(index=False).encode("utf-8"), file_name="flaresense_observation_register.csv", mime="text/csv")
    st.markdown("### Satellite confidence distribution")
    dist = review["confidence"].value_counts().rename_axis("Confidence").reset_index(name="Observations")
    if not dist.empty:
        st.bar_chart(dist.set_index("Confidence"))
    st.caption("Triage categories above are simple satellite-only sorting aids based on confidence labels and FRP. They are not official severity classifications.")

st.divider()
st.markdown("<span class='small-muted'>🔥 FlareSense · Multi-source wildfire monitoring research prototype</span>", unsafe_allow_html=True)
st.caption("Sources: NASA FIRMS satellite observations and Open-Meteo weather context. Ground sensor inputs are simulated. Thermal anomalies may include false positives and satellites can miss fires because of cloud, canopy and revisit limitations. Not an operational emergency warning service.")
