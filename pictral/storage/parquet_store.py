from __future__ import annotations
import pandas as pd
from pictral.config import settings
from pictral.exceptions import StorageError
from pictral.utils.logger import get_logger

logger = get_logger(__name__)

SCHEMA: dict[str, str] = {
    "path": "string",
    "hash": "string",
    "fecha": "datetime64[ns]",
    "año": "Int64",
    "mes": "Int64",
    "lat": "float64",
    "lon": "float64",
    "tiene_gps": "bool",
    "camara": "string",
    "fabricante": "string",
    "modelo": "string",
    "ciudad": "string",
    "pais": "string",
    "cluster_id": "Int64",
    "trip_id": "Int64",
    "gps_source": "string",
}


class ParquetStore:
    def __init__(self) -> None:
        self.path = settings.parquet_path

    def exists(self) -> bool:
        return self.path.exists()

    def save(self, df: pd.DataFrame) -> None:
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            df = self._enforce_schema(df)
            df.to_parquet(self.path, engine="pyarrow", compression="snappy", index=False)
            logger.info("parquet_saved", path=str(self.path), rows=len(df))
        except Exception as e:
            raise StorageError(f"Failed to save parquet: {e}") from e

    def load(self, columns: list[str] | None = None) -> pd.DataFrame:
        if not self.exists():
            return pd.DataFrame(columns=list(SCHEMA.keys()))
        try:
            df = pd.read_parquet(self.path, engine="pyarrow", columns=columns)
            logger.info("parquet_loaded", rows=len(df))
            return df
        except Exception as e:
            raise StorageError(f"Failed to load parquet: {e}") from e

    def load_filtered(
        self,
        año: int | None = None,
        pais: str | None = None,
        ciudad: str | None = None,
        camara: str | None = None,
        solo_con_gps: bool = False,
    ) -> pd.DataFrame:
        df = self.load()
        if año is not None:
            df = df[df["año"] == año]
        if pais:
            df = df[df["pais"].str.contains(pais, case=False, na=False)]
        if ciudad:
            df = df[df["ciudad"].str.contains(ciudad, case=False, na=False)]
        if camara:
            df = df[df["camara"].str.contains(camara, case=False, na=False)]
        if solo_con_gps:
            df = df[df["tiene_gps"] == True]
        return df

    @staticmethod
    def _enforce_schema(df: pd.DataFrame) -> pd.DataFrame:
        for col, dtype in SCHEMA.items():
            if col not in df.columns:
                df[col] = None
            try:
                if dtype == "datetime64[ns]":
                    df[col] = pd.to_datetime(df[col], errors="coerce")
                elif dtype == "bool":
                    df[col] = df[col].fillna(False).astype(bool)
                else:
                    df[col] = df[col].astype(dtype)
            except (ValueError, TypeError):
                pass
        return df
