from __future__ import annotations
from dataclasses import dataclass, field
from datetime import datetime

import pandas as pd

from pictral.config import settings
from pictral.geo.converter import haversine
from pictral.utils.logger import get_logger

logger = get_logger(__name__)


@dataclass
class Trip:
    trip_id: int
    start_date: datetime
    end_date: datetime
    photo_count: int
    locations: list[str] = field(default_factory=list)
    countries: list[str] = field(default_factory=list)
    lat_center: float | None = None
    lon_center: float | None = None

    @property
    def duration_days(self) -> float:
        return (self.end_date - self.start_date).total_seconds() / 86400

    @property
    def name(self) -> str:
        if self.locations:
            return f"Viaje a {', '.join(self.locations[:3])}"
        return f"Viaje {self.trip_id}"


def detect_trips(
    df: pd.DataFrame,
    gap_hours: float | None = None,
    distance_km: float | None = None,
) -> tuple[pd.DataFrame, list[Trip]]:
    gap_hours = gap_hours or settings.trip_gap_hours
    distance_km = distance_km or settings.trip_distance_km

    df = df.copy()
    df["trip_id"] = -1

    valid = df[df["tiene_gps"] & df["fecha"].notna()].copy()
    valid = valid.sort_values("fecha").reset_index(drop=True)

    if len(valid) < 2:
        return df, []

    valid["_next_lat"] = valid["lat"].shift(-1)
    valid["_next_lon"] = valid["lon"].shift(-1)
    valid["_next_fecha"] = valid["fecha"].shift(-1)

    valid["_dist_km"] = valid.apply(
        lambda row: haversine(row["lat"], row["lon"], row["_next_lat"], row["_next_lon"])
        if pd.notna(row["_next_lat"]) else 0,
        axis=1,
    )
    valid["_time_gap_h"] = (valid["_next_fecha"] - valid["fecha"]).dt.total_seconds() / 3600
    valid["_is_break"] = (valid["_time_gap_h"] > gap_hours) | (valid["_dist_km"] > distance_km)

    trip_id = 0
    ids = []
    for _, row in valid.iterrows():
        ids.append(trip_id)
        if row["_is_break"]:
            trip_id += 1

    valid["trip_id"] = ids
    df.loc[valid.index, "trip_id"] = valid["trip_id"]

    trips = _build_trips(valid)
    logger.info("trips_detected", count=len(trips))
    return df, trips


def _build_trips(df: pd.DataFrame) -> list[Trip]:
    trips = []
    for trip_id, group in df.groupby("trip_id"):
        cities = group["ciudad"].dropna().unique().tolist() if "ciudad" in group.columns else []
        countries = group["pais"].dropna().unique().tolist() if "pais" in group.columns else []
        trips.append(Trip(
            trip_id=int(trip_id),
            start_date=group["fecha"].min(),
            end_date=group["fecha"].max(),
            photo_count=len(group),
            locations=cities,
            countries=countries,
            lat_center=group["lat"].mean(),
            lon_center=group["lon"].mean(),
        ))
    return sorted(trips, key=lambda t: t.start_date)
