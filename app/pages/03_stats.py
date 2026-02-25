import streamlit as st
import pandas as pd
import plotly.express as px

st.set_page_config(page_title="Estadísticas | Pictral", page_icon="📊", layout="wide")
st.title("📊 Tu historia en fotos")

df: pd.DataFrame | None = st.session_state.get("df")

if df is None or df.empty:
    st.warning("⚠️ No hay datos cargados.")
    st.stop()

from pictral.analysis.stats import compute_stats, detect_events
from pictral.geo.trip_detector import detect_trips

stats = compute_stats(df)

# KPIs
c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Total fotos", f"{stats.total_fotos:,}")
c2.metric("Con GPS", f"{stats.fotos_con_gps:,}", f"{stats.pct_geotagged:.1f}%")
c3.metric("Países", stats.paises_visitados)
c4.metric("Ciudades", stats.ciudades_fotografiadas)
c5.metric("Años activos", stats.años_activos)

st.divider()

col1, col2 = st.columns(2)

with col1:
    st.subheader("📅 Fotos por año")
    if stats.fotos_por_año:
        fig = px.bar(x=list(stats.fotos_por_año.keys()), y=list(stats.fotos_por_año.values()),
                     labels={"x": "Año", "y": "Fotos"}, color_discrete_sequence=["#4F8BF9"])
        st.plotly_chart(fig, use_container_width=True)

with col2:
    st.subheader("📆 Fotos por mes")
    if stats.fotos_por_mes:
        fig = px.bar(x=list(stats.fotos_por_mes.keys()), y=list(stats.fotos_por_mes.values()),
                     labels={"x": "Mes", "y": "Fotos"}, color_discrete_sequence=["#36B37E"])
        st.plotly_chart(fig, use_container_width=True)

col3, col4 = st.columns(2)

with col3:
    st.subheader("🌍 Top países")
    if stats.fotos_por_pais:
        fig = px.bar(x=list(stats.fotos_por_pais.values()), y=list(stats.fotos_por_pais.keys()),
                     orientation="h", labels={"x": "Fotos", "y": "País"},
                     color_discrete_sequence=["#FF5630"])
        fig.update_layout(yaxis=dict(autorange="reversed"))
        st.plotly_chart(fig, use_container_width=True)

with col4:
    st.subheader("📷 Cámaras")
    if stats.fotos_por_camara:
        fig = px.pie(values=list(stats.fotos_por_camara.values()),
                     names=list(stats.fotos_por_camara.keys()), hole=0.4)
        st.plotly_chart(fig, use_container_width=True)

# Línea de tiempo
st.subheader("📈 Actividad a lo largo del tiempo")
if "fecha" in df.columns and df["fecha"].notna().any():
    timeline = df.groupby(df["fecha"].dt.to_period("M"))["path"].count().reset_index()
    timeline["fecha"] = timeline["fecha"].dt.to_timestamp()
    timeline.columns = ["fecha", "fotos"]
    fig = px.area(timeline, x="fecha", y="fotos", color_discrete_sequence=["#667eea"])
    st.plotly_chart(fig, use_container_width=True)

# Viajes
st.subheader("✈️ Viajes detectados")
_, trips = detect_trips(df)
if trips:
    trip_data = [{
        "Viaje": t.name,
        "Inicio": t.start_date.strftime("%d/%m/%Y"),
        "Fin": t.end_date.strftime("%d/%m/%Y"),
        "Días": f"{t.duration_days:.0f}",
        "Fotos": t.photo_count,
        "Países": ", ".join(t.countries) if t.countries else "—",
    } for t in trips]
    st.dataframe(pd.DataFrame(trip_data), use_container_width=True, hide_index=True)
else:
    st.info("No se detectaron viajes con los parámetros actuales.")

# Eventos
st.subheader("🎉 Días con pico de actividad")
events = detect_events(df)
if not events.empty:
    st.dataframe(events[["fecha", "count", "z_score"]].rename(
        columns={"fecha": "Fecha", "count": "Fotos", "z_score": "Score"}),
        use_container_width=True, hide_index=True)
