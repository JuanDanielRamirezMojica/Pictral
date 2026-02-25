from __future__ import annotations
import numpy as np
import pandas as pd
from sklearn.cluster import DBSCAN

from pictral.config import settings
from pictral.geo.converter import EARTH_RADIUS_KM, coords_to_radians
from pictral.utils.logger import get_logger

logger = get_logger(__name__)


def cluster_photos(
    df: pd.DataFrame,
    eps_km: float | None = None,
    min_samples: int | None = None,
    algorithm: str = "dbscan",
) -> pd.DataFrame:
    eps_km = eps_km or settings.dbscan_eps_km
    min_samples = min_samples or settings.dbscan_min_samples

    df = df.copy()
    df["cluster_id"] = -1

    geo_mask = df["tiene_gps"] & df["lat"].notna() & df["lon"].notna()
    geo_df = df[geo_mask]

    if len(geo_df) < min_samples:
        logger.warning("insufficient_gps_photos", count=len(geo_df))
        return df

    coords_rad = coords_to_radians(geo_df["lat"].values, geo_df["lon"].values)

    if algorithm == "hdbscan":
        labels = _run_hdbscan(coords_rad, min_samples)
    else:
        labels = _run_dbscan(coords_rad, eps_km, min_samples)

    df.loc[geo_mask, "cluster_id"] = labels

    n_clusters = len(set(labels)) - (1 if -1 in labels else 0)
    logger.info("clustering_complete", algorithm=algorithm, eps_km=eps_km, n_clusters=n_clusters)

    return df


def _run_dbscan(coords_rad: np.ndarray, eps_km: float, min_samples: int) -> np.ndarray:
    eps_rad = eps_km / EARTH_RADIUS_KM
    db = DBSCAN(eps=eps_rad, min_samples=min_samples, algorithm="ball_tree", metric="haversine", n_jobs=-1)
    return db.fit_predict(coords_rad)


def _run_hdbscan(coords_rad: np.ndarray, min_cluster_size: int) -> np.ndarray:
    try:
        import hdbscan
        clusterer = hdbscan.HDBSCAN(min_cluster_size=min_cluster_size, metric="haversine")
        return clusterer.fit_predict(coords_rad)
    except ImportError:
        logger.warning("hdbscan_not_installed", fallback="dbscan")
        return _run_dbscan(coords_rad, 0.5, min_cluster_size)


def get_cluster_centers(df: pd.DataFrame) -> pd.DataFrame:
    clustered = df[df["cluster_id"] >= 0]
    if clustered.empty:
        return pd.DataFrame()

    return (
        clustered.groupby("cluster_id")
        .agg(
            lat_center=("lat", "mean"),
            lon_center=("lon", "mean"),
            count=("path", "count"),
            ciudad=("ciudad", lambda x: x.mode()[0] if not x.mode().empty else None),
            pais=("pais", lambda x: x.mode()[0] if not x.mode().empty else None),
        )
        .reset_index()
    )
