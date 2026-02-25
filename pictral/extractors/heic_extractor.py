from __future__ import annotations
from datetime import datetime
from pathlib import Path
from typing import Any

from pictral.extractors.base import BaseExtractor, PhotoMetadata
from pictral.extractors.exif_extractor import _dms_to_decimal, _EXIF_DATE_FMT
from pictral.utils.logger import get_logger

logger = get_logger(__name__)
_SUPPORTED = frozenset({".heic", ".heif"})


class HEICExtractor(BaseExtractor):
    @property
    def name(self) -> str:
        return "HEICExtractor"

    def can_handle(self, path: Path) -> bool:
        return path.suffix.lower() in _SUPPORTED

    def extract(self, path: Path) -> PhotoMetadata:
        meta = PhotoMetadata(path=path)
        try:
            import pillow_heif
            from PIL import Image
            from PIL.ExifTags import TAGS, GPSTAGS

            pillow_heif.register_heif_opener()

            with Image.open(path) as img:
                exif_data = img._getexif()  # type: ignore
                if not exif_data:
                    meta.extraction_errors.append("no_heic_exif")
                    return meta

            named_tags: dict[str, Any] = {TAGS.get(k, str(k)): v for k, v in exif_data.items()}

            for date_field in ("DateTimeOriginal", "DateTimeDigitized", "DateTime"):
                if date_field in named_tags:
                    try:
                        meta.fecha = datetime.strptime(str(named_tags[date_field]), _EXIF_DATE_FMT)
                        break
                    except ValueError:
                        continue

            fabricante = named_tags.get("Make", "").strip() or None
            modelo = named_tags.get("Model", "").strip() or None
            meta.fabricante = fabricante
            meta.modelo = modelo
            if fabricante and modelo:
                meta.camara = modelo if modelo.startswith(fabricante) else f"{fabricante} {modelo}"
            else:
                meta.camara = modelo or fabricante

            gps_info_raw = named_tags.get("GPSInfo")
            if gps_info_raw and isinstance(gps_info_raw, dict):
                gps = {GPSTAGS.get(k, k): v for k, v in gps_info_raw.items()}
                lat_dms = gps.get("GPSLatitude")
                lon_dms = gps.get("GPSLongitude")
                if lat_dms and lon_dms:
                    lat = _dms_to_decimal(lat_dms, gps.get("GPSLatitudeRef", "N"))
                    lon = _dms_to_decimal(lon_dms, gps.get("GPSLongitudeRef", "E"))
                    if -90 <= lat <= 90 and -180 <= lon <= 180 and not (lat == 0 and lon == 0):
                        meta.lat = round(lat, 7)
                        meta.lon = round(lon, 7)
                        meta.gps_source = "exif"

        except ImportError:
            meta.extraction_errors.append("pillow_heif_not_installed")
        except Exception as e:
            meta.extraction_errors.append(str(e))

        return meta
