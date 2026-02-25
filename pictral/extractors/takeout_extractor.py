from __future__ import annotations
import json
from datetime import datetime, timezone
from pathlib import Path

from pictral.extractors.base import BaseExtractor, PhotoMetadata
from pictral.utils.logger import get_logger

logger = get_logger(__name__)


class TakeoutExtractor(BaseExtractor):
    @property
    def name(self) -> str:
        return "TakeoutExtractor"

    def can_handle(self, path: Path) -> bool:
        return bool(self._find_json(path))

    def extract(self, path: Path) -> PhotoMetadata:
        meta = PhotoMetadata(path=path)
        json_path = self._find_json(path)

        if not json_path:
            meta.extraction_errors.append("no_takeout_json")
            return meta

        try:
            data = json.loads(json_path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError) as e:
            meta.extraction_errors.append(f"json_parse_error: {e}")
            return meta

        geo = data.get("geoDataExif") or data.get("geoData")
        if geo:
            lat = geo.get("latitude")
            lon = geo.get("longitude")
            if lat and lon and not (lat == 0.0 and lon == 0.0):
                meta.lat = round(float(lat), 7)
                meta.lon = round(float(lon), 7)
                meta.gps_source = "takeout"

        timestamp_str = (
            data.get("photoTakenTime", {}).get("timestamp")
            or data.get("creationTime", {}).get("timestamp")
        )
        if timestamp_str:
            try:
                meta.fecha = datetime.fromtimestamp(int(timestamp_str), tz=timezone.utc).replace(tzinfo=None)
            except (ValueError, OSError):
                pass

        return meta

    @staticmethod
    def _find_json(path: Path) -> Path | None:
        for candidate in [
            path.parent / f"{path.name}.json",
            path.with_suffix(".json"),
            path.parent / f"{path.stem}.json",
        ]:
            if candidate.exists():
                return candidate
        return None
