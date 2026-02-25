from __future__ import annotations
import math
import numpy as np

EARTH_RADIUS_KM = 6371.0


def haversine(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = EARTH_RADIUS_KM
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlam = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlam / 2) ** 2
    return r * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def coords_to_radians(lats: np.ndarray, lons: np.ndarray) -> np.ndarray:
    return np.column_stack([np.radians(lats), np.radians(lons)])


def round_coordinates(lat: float, lon: float, precision: int = 2) -> tuple[float, float]:
    return round(lat, precision), round(lon, precision)
