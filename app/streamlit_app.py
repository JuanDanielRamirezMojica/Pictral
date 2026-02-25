import streamlit as st

st.set_page_config(
    page_title="Pictral",
    page_icon="🗺️",
    layout="wide",
    initial_sidebar_state="expanded",
)

import pandas as pd
from pathlib import Path

from pictral.core.processor import PhotoPipeline
from pictral.geo.clustering import cluster_photos
from pictral.analysis.stats import compute_stats
from pictral.storage.parquet_store import ParquetStore
from pictral.utils.logger import setup_logging

setup_logging()


def get_df() -> pd.DataFrame | None:
    return st.session_state.get("df")


def set_df(df: pd.DataFrame) -> None:
    st.session_state["df"] = df


# ── UI ────────────────────────────────────────────────────────────────────────

st.title("🗺️ Pictral")
st.caption("Explora tu historia fotográfica geolocalizada")

with st.sidebar:
    st.header("⚙️ Configuración")

    folder_input = st.text_area(
        "📁 Carpetas de fotos (una por línea):",
        placeholder="C:\\Users\\TuNombre\\Pictures\nD:\\FotosViajes",
        help="Puedes agregar múltiples carpetas incluyendo discos externos",
    )

    col1, col2 = st.columns(2)
    with col1:
        max_workers = st.slider("Workers", 1, 8, 4)
    with col2:
        force_reprocess = st.checkbox("Reprocesar todo", value=False)

    use_clustering = st.checkbox("Activar clustering", value=True)
    eps_km = st.slider("Radio cluster (km)", 0.1, 10.0, 0.5, 0.1)

    process_btn = st.button("🚀 Procesar fotos", type="primary", use_container_width=True)

    st.divider()

    store = ParquetStore()
    if store.exists():
        if st.button("📂 Cargar cache existente", use_container_width=True):
            with st.spinner("Cargando..."):
                df = store.load()
                set_df(df)
            st.success(f"✅ {len(df):,} fotos cargadas desde cache")

# ── Procesamiento ─────────────────────────────────────────────────────────────

if process_btn:
    roots = [line.strip() for line in folder_input.split("\n") if line.strip()]

    if not roots:
        st.error("⚠️ Agrega al menos una carpeta")
    else:
        progress_bar = st.progress(0)
        status = st.empty()

        def update_progress(current: int, total: int) -> None:
            progress_bar.progress(int(current / total * 100))
            status.text(f"Procesando {current:,} / {total:,} imágenes...")

        with st.spinner("Iniciando pipeline..."):
            try:
                pipeline = PhotoPipeline(
                    max_workers=max_workers,
                    use_cache=True,
                    on_progress=update_progress,
                )
                df = pipeline.run(roots, force_reprocess=force_reprocess)

                if use_clustering and not df.empty:
                    status.text("🔗 Calculando clusters...")
                    df = cluster_photos(df, eps_km=eps_km)
                    store = ParquetStore()
                    store.save(df)

                set_df(df)
                progress_bar.progress(100)
                status.text("✅ ¡Procesamiento completado!")

            except Exception as e:
                st.error(f"❌ Error: {e}")

# ── Dashboard ─────────────────────────────────────────────────────────────────

df = get_df()

if df is not None and not df.empty:
    stats = compute_stats(df)

    st.subheader("📊 Resumen de tu colección")
    k1, k2, k3, k4, k5 = st.columns(5)
    k1.metric("📷 Total fotos", f"{stats.total_fotos:,}")
    k2.metric("📍 Con GPS", f"{stats.fotos_con_gps:,}", f"{stats.pct_geotagged:.1f}%")
    k3.metric("🌍 Países", stats.paises_visitados)
    k4.metric("🏙️ Ciudades", stats.ciudades_fotografiadas)
    k5.metric("📅 Años activos", stats.años_activos)

    st.subheader("🏆 Tops personales")
    t1, t2, t3, t4 = st.columns(4)
    t1.info(f"📍 Ciudad favorita\n\n**{stats.ciudad_top or 'Sin datos'}**")
    t2.info(f"🌍 País top\n\n**{stats.pais_top or 'Sin datos'}**")
    t3.info(f"📷 Cámara favorita\n\n**{stats.camara_top or 'Sin datos'}**")
    t4.info(f"📅 Mes más activo\n\n**{stats.mes_top or 'Sin datos'}**")

    st.divider()
    st.info("👈 Usa el menú lateral para ver el **Mapa**, **Estadísticas** y **Privacidad**")

    with st.expander("🔍 Ver datos"):
        cols = ["path", "fecha", "ciudad", "pais", "camara", "tiene_gps", "cluster_id"]
        show_cols = [c for c in cols if c in df.columns]
        st.dataframe(df[show_cols].head(200), use_container_width=True)

else:
    st.info("👈 Configura tus carpetas de fotos en el panel lateral y presiona **Procesar fotos**")

    with st.expander("ℹ️ ¿Qué es Pictral?"):
        st.markdown("""
        **Pictral** analiza tu colección de fotos local y genera:

        - 🗺️ **Mapa interactivo** con heatmap y clustering geográfico
        - 📊 **Estadísticas personales**: países visitados, cámara más usada, mes favorito
        - ✈️ **Detección automática de viajes**
        - 🔒 **Herramientas de privacidad**: anonimizar o eliminar GPS

        **Compatible con:** Android · iPhone · Google Takeout · DSLRs · PNG · HEIC
        
        Todo se procesa **localmente** en tu PC. Tus fotos nunca salen de tu máquina.
        """)
