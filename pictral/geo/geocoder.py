from __future__ import annotations
import json
import time
from pathlib import Path

from geopy.exc import GeocoderServiceError, GeocoderTimedOut
from geopy.geocoders import Nominatim

from pictral.config import settings
from pictral.utils.logger import get_logger

logger = get_logger(__name__)
_GRID_RESOLUTION = 0.01


class ReverseGeocoder:
    def __init__(self) -> None:
        self._geolocator = Nominatim(
            user_agent=settings.geocoding_user_agent,
            timeout=settings.geocoding_timeout,
        )
        self._cache: dict[str, dict[str, str | None]] = {}
        self._cache_path: Path = settings.geocoding_cache_path
        self._request_count = 0
        self._load_cache()

    def reverse(self, lat: float, lon: float) -> dict[str, str | None]:
        key = self._snap_key(lat, lon)
        if key in self._cache:
            return self._cache[key]
        result = self._query_api(lat, lon)
        self._cache[key] = result
        self._request_count += 1
        if self._request_count % 50 == 0:
            self._save_cache()
        return result

    def reverse_batch(self, coords: list[tuple[float, float]]) -> list[dict[str, str | None]]:
        results = []
        unique_keys: dict[str, dict] = {}
        for lat, lon in coords:
            key = self._snap_key(lat, lon)
            if key not in unique_keys:
                unique_keys[key] = self.reverse(lat, lon)
                time.sleep(1.1)
            results.append(unique_keys[key])
        self._save_cache()
        return results

    def save_cache(self) -> None:
        self._save_cache()

    @staticmethod
    def _snap_key(lat: float, lon: float) -> str:
        slat = round(lat / _GRID_RESOLUTION) * _GRID_RESOLUTION
        slon = round(lon / _GRID_RESOLUTION) * _GRID_RESOLUTION
        return f"{slat:.4f},{slon:.4f}"

    def _query_api(self, lat: float, lon: float) -> dict[str, str | None]:
        try:
            location = self._geolocator.reverse(f"{lat}, {lon}", language="en", exactly_one=True)
            if not location:
                return {"ciudad": None, "pais": None}
            address = location.raw.get("address", {})
            ciudad = (
                address.get("city")
                or address.get("town")
                or address.get("village")
                or address.get("municipality")
            )
            return {"ciudad": ciudad, "pais": address.get("country")}
        except (GeocoderTimedOut, GeocoderServiceError) as e:
            logger.warning("geocoding_error", lat=lat, lon=lon, error=str(e))
            return {"ciudad": None, "pais": None}

    def _load_cache(self) -> None:
        if self._cache_path.exists():
            try:
                with open(self._cache_path, encoding="utf-8") as f:
                    self._cache = json.load(f)
                logger.info("geocoding_cache_loaded", entries=len(self._cache))
            except (json.JSONDecodeError, OSError):
                self._cache = {}

    def _save_cache(self) -> None:
        try:
            with open(self._cache_path, "w", encoding="utf-8") as f:
                json.dump(self._cache, f, ensure_ascii=False)
        except OSError as e:
            logger.error("cache_save_error", error=str(e))
