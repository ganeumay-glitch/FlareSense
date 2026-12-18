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
