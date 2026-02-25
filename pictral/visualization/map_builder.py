from __future__ import annotations
import base64
from io import BytesIO
from pathlib import Path

import folium
import pandas as pd
from folium.plugins import HeatMap, MarkerCluster

from pictral.geo.clustering import get_cluster_centers
from pictral.utils.logger import get_logger

logger = get_logger(__name__)


def build_map(
    df: pd.DataFrame,
    show_heatmap: bool = True,
    show_clusters: bool = True,
    max_thumbnail_photos: int = 5,
) -> folium.Map:
    geo_df = df[df["tiene_gps"].fillna(False) & df["lat"].notna() & df["lon"].notna()]

    if geo_df.empty:
        return folium.Map(location=[20, 0], zoom_start=2)

    m = folium.Map(
        location=[geo_df["lat"].mean(), geo_df["lon"].mean()],
        zoom_start=_estimate_zoom(geo_df),
        tiles="CartoDB positron",
        prefer_canvas=True,
    )

    folium.TileLayer("OpenStreetMap", name="Street Map").add_to(m)
    folium.TileLayer("CartoDB dark_matter", name="Dark Mode").add_to(m)

    if show_heatmap:
        HeatMap(
            geo_df[["lat", "lon"]].values.tolist(),
            name="🔥 Heatmap",
            radius=15,
            blur=10,
            gradient={0.2: "blue", 0.5: "lime", 0.8: "orange", 1.0: "red"},
        ).add_to(m)

    if show_clusters:
        _add_cluster_markers(m, df, max_thumbnail_photos)

    folium.LayerControl(collapsed=False).add_to(m)
    return m


def save_map(m: folium.Map, output_path: Path) -> Path:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    m.save(str(output_path))
    return output_path


def map_to_html(m: folium.Map) -> str:
    return m._repr_html_()


def _na_to_str(val, default: str = "") -> str:
    """Convierte cualquier valor pandas NA/None a string de forma segura."""
    if val is None:
        return default
    try:
        import pandas as pd
        if pd.isna(val):
            return default
    except (TypeError, ValueError):
        pass
    return str(val).strip() or default


def _add_cluster_markers(m: folium.Map, df: pd.DataFrame, max_photos: int) -> None:
    cluster_centers = get_cluster_centers(df)
    mc = MarkerCluster(name="📷 Fotos por lugar").add_to(m)

    if cluster_centers.empty:
        # ← FIX: fillna(False) antes de filtrar con booleano
        geo_df = df[df["tiene_gps"].fillna(False)].head(500)
        for _, row in geo_df.iterrows():
            folium.CircleMarker(
                location=[row["lat"], row["lon"]],
                radius=4,
                popup=str(row.get("fecha", ""))[:10],
                color="#3388ff",
                fill=True,
            ).add_to(mc)
        return
    
    for _, center in cluster_centers.iterrows():
        cluster_photos = df[df["cluster_id"] == int(center["cluster_id"])].head(max_photos)

        thumbs_html = ""
        for _, photo in cluster_photos.iterrows():
            thumb = _get_thumbnail_b64(Path(_na_to_str(photo["path"])))
            if thumb:
                thumbs_html += (
                    f'<img src="data:image/jpeg;base64,{thumb}" '
                    f'style="width:70px;height:70px;object-fit:cover;margin:2px;border-radius:3px;">'
                )

        ciudad = _na_to_str(center.get("ciudad"), default="Lugar desconocido")
        pais = _na_to_str(center.get("pais"), default="")
        count = int(center["count"])

        location_str = ciudad
        if pais:
            location_str = f"{ciudad}, {pais}"

        popup_html = f"""
        <div style="font-family:sans-serif;min-width:180px;">
            <b>📍 {location_str}</b><br>
            <small>{count} fotos</small><br>
            <div style="margin-top:5px;">{thumbs_html}</div>
        </div>"""

        folium.Marker(
            location=[center["lat_center"], center["lon_center"]],
            popup=folium.Popup(popup_html, max_width=320),
            tooltip=f"📷 {count} fotos — {ciudad}",
            icon=folium.Icon(color="blue", icon="camera", prefix="fa"),
        ).add_to(mc)


def _get_thumbnail_b64(path: Path, size: tuple[int, int] = (70, 70)) -> str | None:
    if not path or not path.exists():
        return None
    try:
        from PIL import Image
        with Image.open(path) as img:
            img.thumbnail(size, Image.LANCZOS)
            buf = BytesIO()
            img.save(buf, format="JPEG", quality=60)
            return base64.b64encode(buf.getvalue()).decode()
    except Exception:
        return None


def _estimate_zoom(geo_df: pd.DataFrame) -> int:
    max_range = max(
        geo_df["lat"].max() - geo_df["lat"].min(),
        geo_df["lon"].max() - geo_df["lon"].min()
    )
    if max_range < 0.1: return 14
    if max_range < 1:   return 11
    if max_range < 10:  return 7
    if max_range < 50:  return 5
    return 3