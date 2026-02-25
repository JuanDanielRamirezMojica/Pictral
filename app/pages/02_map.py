import streamlit as st
import pandas as pd
from streamlit.components.v1 import html

st.set_page_config(page_title="Mapa | Pictral", page_icon="🗺️", layout="wide")
st.title("🗺️ Mapa interactivo")

df: pd.DataFrame | None = st.session_state.get("df")

if df is None or df.empty:
    st.warning("⚠️ No hay datos. Ve a la página principal y procesa tus fotos primero.")
    st.stop()

from pictral.visualization.map_builder import build_map, map_to_html

with st.sidebar:
    st.header("🔽 Filtros")
    años = sorted(df["año"].dropna().unique().astype(int).tolist())
    años_sel = st.multiselect("Año", años, default=años)
    paises = sorted(df["pais"].dropna().unique().tolist())
    paises_sel = st.multiselect("País", paises)
    camaras = sorted(df["camara"].dropna().unique().tolist())
    camara_sel = st.selectbox("Cámara", ["Todas"] + camaras)
    solo_gps = st.checkbox("Solo fotos con GPS", value=True)
    show_heatmap = st.checkbox("Heatmap", value=True)
    show_clusters = st.checkbox("Clusters", value=True)

filtered = df.copy()
if años_sel:
    filtered = filtered[filtered["año"].isin(años_sel)]
if paises_sel:
    filtered = filtered[filtered["pais"].isin(paises_sel)]
if camara_sel != "Todas":
    filtered = filtered[filtered["camara"] == camara_sel]
if solo_gps:
    filtered = filtered[filtered["tiene_gps"] == True]

st.caption(f"Mostrando **{len(filtered):,}** de {len(df):,} fotos")

if filtered.empty:
    st.warning("Ninguna foto coincide con los filtros seleccionados.")
else:
    with st.spinner("Generando mapa..."):
        m = build_map(filtered, show_heatmap=show_heatmap, show_clusters=show_clusters)
        html(map_to_html(m), height=580)

    # Galería por cluster
    if "cluster_id" in filtered.columns:
        clusters = sorted(filtered[filtered["cluster_id"] >= 0]["cluster_id"].unique().tolist())
        if clusters:
            st.subheader("📷 Fotos por cluster")
            selected = st.selectbox("Cluster", clusters, format_func=lambda c: f"Cluster {c}")
            photos = filtered[filtered["cluster_id"] == selected].head(20)
            cols = st.columns(5)
            for i, (_, row) in enumerate(photos.iterrows()):
                with cols[i % 5]:
                    try:
                        st.image(row["path"], use_column_width=True, caption=str(row.get("fecha", ""))[:10])
                    except Exception:
                        st.caption(f"📷 {Path(row['path']).name}")
