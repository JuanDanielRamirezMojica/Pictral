from __future__ import annotations
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path


@dataclass
class PhotoMetadata:
    path: Path
    hash: str = ""
    fecha: datetime | None = None
    año: int | None = None
    mes: int | None = None
    lat: float | None = None
    lon: float | None = None
    tiene_gps: bool = False
    camara: str | None = None
    fabricante: str | None = None
    modelo: str | None = None
    ciudad: str | None = None
    pais: str | None = None
    cluster_id: int | None = None
    gps_source: str = "none"
    extraction_errors: list[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        # Solo deriva año/mes de fecha
        if self.fecha:
            self.año = self.fecha.year
            self.mes = self.fecha.month
        # NO calcular tiene_gps aquí — se asigna explícitamente
        # en el extractor después de setear lat/lon

    def to_dict(self) -> dict:
        # Recalcular tiene_gps al momento de serializar
        tiene_gps = self.lat is not None and self.lon is not None
        return {
            "path": str(self.path),
            "hash": self.hash,
            "fecha": self.fecha,
            "año": self.año,
            "mes": self.mes,
            "lat": self.lat,
            "lon": self.lon,
            "tiene_gps": tiene_gps,
            "camara": self.camara,
            "fabricante": self.fabricante,
            "modelo": self.modelo,
            "ciudad": self.ciudad,
            "pais": self.pais,
            "cluster_id": self.cluster_id,
            "gps_source": self.gps_source,
        }

class BaseExtractor(ABC):
    @abstractmethod
    def can_handle(self, path: Path) -> bool: ...

    @abstractmethod
    def extract(self, path: Path) -> PhotoMetadata: ...

    @property
    @abstractmethod
    def name(self) -> str: ...
