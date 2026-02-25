from pathlib import Path
from typing import Literal
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_prefix="PICTRAL_",
        case_sensitive=False,
    )

    # Paths
    data_dir: Path = Field(default=Path("data"))
    cache_dir: Path = Field(default=Path("data/cache"))
    export_dir: Path = Field(default=Path("data/exports"))
    log_dir: Path = Field(default=Path("data/logs"))

    # Processing
    max_workers: int = Field(default=4, ge=1, le=32)
    chunk_size: int = Field(default=500)
    supported_extensions: frozenset[str] = frozenset({".jpg", ".jpeg", ".png", ".heic", ".heif"})

    # Geocoding
    geocoding_user_agent: str = "Pictral/0.1"
    geocoding_timeout: int = 10

    # Clustering
    dbscan_eps_km: float = Field(default=0.5)
    dbscan_min_samples: int = Field(default=3)
    trip_gap_hours: float = Field(default=6.0)
    trip_distance_km: float = Field(default=50.0)

    # Privacy
    anonymize_precision: int = Field(default=2)

    # Storage
    storage_backend: Literal["parquet", "postgres"] = "parquet"

    # Logging
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"

    @field_validator("cache_dir", "export_dir", "log_dir", mode="before")
    @classmethod
    def ensure_dirs_exist(cls, v: Path) -> Path:
        Path(v).mkdir(parents=True, exist_ok=True)
        return Path(v)

    @property
    def parquet_path(self) -> Path:
        return self.cache_dir / "photos.parquet"

    @property
    def geocoding_cache_path(self) -> Path:
        return self.cache_dir / "geocoding_cache.json"


settings = Settings()
