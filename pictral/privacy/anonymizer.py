from __future__ import annotations
from pathlib import Path
from shutil import copy2

import pandas as pd
import piexif

from pictral.utils.logger import get_logger

logger = get_logger(__name__)


def anonymize_dataframe(df: pd.DataFrame, precision: int = 2) -> pd.DataFrame:
    df = df.copy()
    geo_mask = df["tiene_gps"] == True
    df.loc[geo_mask, "lat"] = df.loc[geo_mask, "lat"].round(precision)
    df.loc[geo_mask, "lon"] = df.loc[geo_mask, "lon"].round(precision)
    logger.info("dataframe_anonymized", affected_rows=int(geo_mask.sum()), precision=precision)
    return df


def list_photos_with_gps(df: pd.DataFrame) -> pd.DataFrame:
    return df[df["tiene_gps"] == True][
        ["path", "lat", "lon", "fecha", "ciudad", "pais", "gps_source"]
    ].copy().reset_index(drop=True)


def remove_gps_from_file(path: Path, backup: bool = True) -> bool:
    if path.suffix.lower() not in {".jpg", ".jpeg"}:
        logger.warning("gps_removal_unsupported_format", path=str(path))
        return False
    try:
        if backup:
            copy2(path, path.with_suffix(".bak" + path.suffix))
        exif_dict = piexif.load(str(path))
        exif_dict["GPS"] = {}
        piexif.insert(piexif.dump(exif_dict), str(path))
        logger.info("gps_removed", path=str(path))
        return True
    except Exception as e:
        logger.error("gps_removal_failed", path=str(path), error=str(e))
        return False
