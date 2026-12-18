# FlareSense — Wildfire Intelligence Prototype

FlareSense is a simple multi-source wildfire monitoring and incident-review prototype. It brings satellite thermal-anomaly observations, nearby weather context and simulated local sensor inputs into one interface.

## Run locally (Windows PowerShell)

From this folder, activate your virtual environment and run:

```powershell
python -m streamlit run app.py
```

Then open the local URL shown by Streamlit (normally http://localhost:8501).

## Data modes

- **Demo preview:** Uses clearly labelled illustrative hotspot records so the interface can be explored without an API key. Nearby weather is requested from Open-Meteo when internet access is available.
- **NASA live data:** Requires a free NASA FIRMS MAP_KEY. Register at https://firms.modaps.eosdis.nasa.gov/api/map_key/ and enter the key in the left sidebar. The key is used for the session and is not written to disk by this app.

## Sources and limitations

- NASA FIRMS active-fire products provide satellite thermal-anomaly detections, not confirmed wildfire perimeters.
- Open-Meteo provides modelled weather context for the selected coordinates; it is not a direct measurement at the fire pixel.
- Local sensor values are simulated and manually adjusted. No physical ESP32 or sensor is connected in this version.
- The review-priority score is a transparent illustrative heuristic, not a trained AI model, probability, validated risk index, fire-spread forecast or official warning.
- Satellite observations can include false positives and can miss fires due to cloud, canopy and satellite revisit limitations. Do not interpret missing detections as proof that an area is safe.

## Install dependencies

```powershell
python -m pip install -r requirements.txt
```

## Stack

Python, Streamlit, Pandas, Requests, Folium, streamlit-folium.
