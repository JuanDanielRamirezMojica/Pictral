from __future__ import annotations
import multiprocessing as mp
from collections.abc import Callable
from pathlib import Path

import pandas as pd
from tqdm import tqdm

from pictral.config import settings
from pictral.core.deduplicator import Deduplicator, compute_hash
from pictral.core.scanner import FolderScanner
from pictral.extractors.coordinator import ExtractionCoordinator
from pictral.storage.parquet_store import ParquetStore
from pictral.utils.logger import get_logger

logger = get_logger(__name__)


def _process_single(args: tuple[str, bool]) -> dict:
    """Worker top-level para multiprocessing (debe ser serializable)."""
    path_str, strict_hash = args
    path = Path(path_str)
    file_hash = compute_hash(path, strict=strict_hash)
    coordinator = ExtractionCoordinator()
    meta = coordinator.process(path, file_hash)
    return meta.to_dict()


class PhotoPipeline:
    def __init__(
        self,
        max_workers: int | None = None,
        use_cache: bool = True,
        on_progress: Callable[[int, int], None] | None = None,
    ) -> None:
        self.max_workers = max_workers or settings.max_workers
        self.use_cache = use_cache
        self.on_progress = on_progress
        self._scanner = FolderScanner()
        self._deduplicator = Deduplicator()
        self._store = ParquetStore()

    def run(self, roots: list[str | Path], force_reprocess: bool = False) -> pd.DataFrame:
        # Cargar cache
        if self.use_cache and not force_reprocess and self._store.exists():
            cached_df = self._store.load()
            cached_hashes = set(cached_df["hash"].dropna())
        else:
            cached_df = pd.DataFrame()
            cached_hashes = set()

        # Escanear
        logger.info("scanning_roots", count=len(roots))
        all_paths = list(self._scanner.scan(roots))
        logger.info("scan_complete", total=len(all_paths))

        # Filtrar pendientes
        pending = self._filter_pending(all_paths, cached_hashes)
        logger.info("pending_processing", count=len(pending))

        if not pending:
            logger.info("nothing_new_to_process")
            return cached_df

        # Procesar en paralelo
        new_records = self._process_parallel(pending)
        new_df = self._cast_types(pd.DataFrame(new_records))

        result = pd.concat([cached_df, new_df], ignore_index=True) if not cached_df.empty else new_df

        self._store.save(result)
        logger.info("pipeline_complete", total_records=len(result))
        return result

    def _filter_pending(self, paths: list[Path], cached_hashes: set[str]) -> list[Path]:
        pending = []
        for path in paths:
            if self._deduplicator.is_duplicate(path):
                continue
            h = compute_hash(path, strict=False)
            if h not in cached_hashes:
                pending.append(path)
        logger.info("deduplication_stats", **self._deduplicator.stats())
        return pending

    def _process_parallel(self, paths: list[Path]) -> list[dict]:
        args = [(str(p), False) for p in paths]
        results = []

        with mp.Pool(processes=self.max_workers) as pool:
            with tqdm(total=len(paths), desc="Procesando imágenes", unit="img") as pbar:
                for i, record in enumerate(pool.imap_unordered(_process_single, args, chunksize=50)):
                    results.append(record)
                    pbar.update(1)
                    if self.on_progress:
                        self.on_progress(i + 1, len(paths))

        return results

    @staticmethod
    def _cast_types(df: pd.DataFrame) -> pd.DataFrame:
        if df.empty:
            return df
        for col, dtype in [("lat", "float64"), ("lon", "float64"), ("año", "Int64"), ("mes", "Int64")]:
            if col in df.columns:
                df[col] = df[col].astype(dtype)
        if "fecha" in df.columns:
            df["fecha"] = pd.to_datetime(df["fecha"], errors="coerce")
        if "tiene_gps" in df.columns:
            df["tiene_gps"] = df["tiene_gps"].fillna(False).astype(bool)
        return df
