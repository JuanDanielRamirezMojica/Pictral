from __future__ import annotations
from datetime import datetime
from pathlib import Path
from typing import Any

import exifread

from pictral.extractors.base import BaseExtractor, PhotoMetadata
from pictral.utils.logger import get_logger

logger = get_logger(__name__)

_SUPPORTED = frozenset({".jpg", ".jpeg", ".png", ".tiff", ".tif"})
_EXIF_DATE_FMT = "%Y:%m:%d %H:%M:%S"


class EXIFExtractor(BaseExtractor):
    @property
    def name(self) -> str:
        return "EXIFExtractor"

    def can_handle(self, path: Path) -> bool:
        return path.suffix.lower() in _SUPPORTED

    def extract(self, path: Path) -> PhotoMetadata:
        meta = PhotoMetadata(path=path)
        try:
            tags = self._read_tags(path)
            if not tags:
                meta.extraction_errors.append("no_exif_tags")
                return meta

            meta.fecha = self._parse_date(tags)
            meta.fabricante, meta.modelo, meta.camara = self._parse_camera(tags)
            lat, lon = self._parse_gps(tags)
            if lat is not None and lon is not None:
                meta.lat = lat
                meta.lon = lon
                meta.tiene_gps = True          # ← esta línea faltaba
                meta.gps_source = "exif"

        except Exception as e:
            from pictral.utils.logger import get_logger
            get_logger(__name__).warning("exif_extraction_error", path=str(path), error=str(e))
            meta.extraction_errors.append(str(e))

        return meta

    @staticmethod
    def _read_tags(path: Path) -> dict[str, Any]:
        with open(path, "rb") as f:
            # Sin stop_tag para leer todos los tags GPS completos
            return exifread.process_file(f, details=False)

    @staticmethod
    def _parse_date(tags: dict) -> datetime | None:
        for tag in ["EXIF DateTimeOriginal", "EXIF DateTimeDigitized", "Image DateTime"]:
            if tag in tags:
                try:
                    return datetime.strptime(str(tags[tag]), _EXIF_DATE_FMT)
                except ValueError:
                    continue
        return None

    @staticmethod
    def _parse_camera(tags: dict) -> tuple[str | None, str | None, str | None]:
        fabricante = str(tags["Image Make"]).strip() if "Image Make" in tags else None
        modelo = str(tags["Image Model"]).strip() if "Image Model" in tags else None
        if fabricante and modelo:
            camara = modelo if modelo.startswith(fabricante) else f"{fabricante} {modelo}"
        else:
            camara = modelo or fabricante
        return fabricante, modelo, camara

    @staticmethod
    def _parse_gps(tags: dict) -> tuple[float | None, float | None]:
        try:
            if "GPS GPSLatitude" not in tags or "GPS GPSLongitude" not in tags:
                return None, None

            lat = _dms_to_decimal(tags["GPS GPSLatitude"].values, str(tags.get("GPS GPSLatitudeRef", "N")))
            lon = _dms_to_decimal(tags["GPS GPSLongitude"].values, str(tags.get("GPS GPSLongitudeRef", "E")))

            if not (-90 <= lat <= 90 and -180 <= lon <= 180):
                return None, None
            if lat == 0.0 and lon == 0.0:
                return None, None

            return round(lat, 7), round(lon, 7)
        except (KeyError, IndexError, ZeroDivisionError, TypeError):
            return None, None


def _dms_to_decimal(dms_values: list, ref: str) -> float:
    """
    Convierte DMS a decimal. Maneja múltiples formatos de fracción EXIF:
    - IFDRational con .num y .den  (exifread estándar)
    - Ratio con numerator/denominator (algunas cámaras)
    - Tuplas (numerador, denominador)
    - Enteros directos
    - Strings como "14469/625"
    """
    def to_float(v) -> float:
        # Caso 1: IFDRational de exifread → tiene .num y .den
        if hasattr(v, "num") and hasattr(v, "den"):
            return v.num / v.den if v.den != 0 else 0.0
        # Caso 2: Fraction o similar → tiene .numerator y .denominator
        if hasattr(v, "numerator") and hasattr(v, "denominator"):
            return v.numerator / v.denominator if v.denominator != 0 else 0.0
        # Caso 3: tupla (numerador, denominador)
        if isinstance(v, tuple) and len(v) == 2:
            return v[0] / v[1] if v[1] != 0 else 0.0
        # Caso 4: string "14469/625"
        if isinstance(v, str) and "/" in v:
            parts = v.split("/")
            return float(parts[0]) / float(parts[1]) if float(parts[1]) != 0 else 0.0
        # Caso 5: número directo
        return float(v)

    deg  = to_float(dms_values[0])
    mins = to_float(dms_values[1])
    secs = to_float(dms_values[2])

    decimal = deg + (mins / 60.0) + (secs / 3600.0)

    if ref in ("S", "W"):
        decimal = -decimal

    return decimal
