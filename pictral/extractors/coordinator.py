from __future__ import annotations
from pathlib import Path

from pictral.extractors.base import BaseExtractor, PhotoMetadata
from pictral.extractors.exif_extractor import EXIFExtractor
from pictral.extractors.heic_extractor import HEICExtractor
from pictral.extractors.takeout_extractor import TakeoutExtractor
from pictral.utils.logger import get_logger

logger = get_logger(__name__)


class ExtractionCoordinator:
    def __init__(self, extra_extractors: list[BaseExtractor] | None = None) -> None:
        self._primary_extractors: list[BaseExtractor] = [
            HEICExtractor(),
            EXIFExtractor(),
        ]
        self._gps_fallback = TakeoutExtractor()
        if extra_extractors:
            self._primary_extractors.extend(extra_extractors)

    def process(self, path: Path, file_hash: str = "") -> PhotoMetadata:
        meta = self._run_primary(path)
        meta.hash = file_hash

        if not meta.tiene_gps and self._gps_fallback.can_handle(path):
            takeout_meta = self._gps_fallback.extract(path)
            if takeout_meta.lat is not None:
                meta.lat = takeout_meta.lat
                meta.lon = takeout_meta.lon
                meta.gps_source = takeout_meta.gps_source
                meta.tiene_gps = True

            if meta.fecha is None and takeout_meta.fecha is not None:
                meta.fecha = takeout_meta.fecha

        if meta.fecha and meta.año is None:
            meta.año = meta.fecha.year
            meta.mes = meta.fecha.month

        return meta

    def _run_primary(self, path: Path) -> PhotoMetadata:
        for extractor in self._primary_extractors:
            if extractor.can_handle(path):
                try:
                    return extractor.extract(path)
                except Exception as e:
                    logger.warning("extractor_failed", extractor=extractor.name, path=str(path), error=str(e))
        return PhotoMetadata(path=path, extraction_errors=["no_extractor_available"])
