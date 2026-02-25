from __future__ import annotations
from dataclasses import dataclass
import pandas as pd

_MONTH_NAMES = {
    1: "Enero", 2: "Febrero", 3: "Marzo", 4: "Abril",
    5: "Mayo", 6: "Junio", 7: "Julio", 8: "Agosto",
    9: "Septiembre", 10: "Octubre", 11: "Noviembre", 12: "Diciembre",
}


@dataclass
class PhotoStats:
    total_fotos: int
    fotos_con_gps: int
    paises_visitados: int
    ciudades_fotografiadas: int
    años_activos: int
    ciudad_top: str | None
    pais_top: str | None
    camara_top: str | None
    mes_top: str | None
    año_top: int | None
    fotos_por_año: dict[int, int]
    fotos_por_mes: dict[str, int]
    fotos_por_pais: dict[str, int]
    fotos_por_camara: dict[str, int]

    @property
    def pct_geotagged(self) -> float:
        return (self.fotos_con_gps / self.total_fotos * 100) if self.total_fotos > 0 else 0.0


def compute_stats(df: pd.DataFrame) -> PhotoStats:
    # En compute_stats(), reemplaza las primeras líneas por:
    ciudad_counts = df["ciudad"].fillna("").replace("", pd.NA).dropna().value_counts()
    pais_counts = df["pais"].fillna("").replace("", pd.NA).dropna().value_counts()
    camara_counts = df["camara"].fillna("").replace("", pd.NA).dropna().value_counts()
    mes_counts = df["mes"].fillna("").replace("", pd.NA).dropna().value_counts()
    año_counts = df["año"].fillna("").replace("", pd.NA).dropna().value_counts()

    mes_top_num = mes_counts.index[0] if not mes_counts.empty else None

    fotos_por_año = {int(k): int(v) for k, v in df.groupby("año")["path"].count().sort_index().items()}
    fotos_por_mes_raw = df.groupby("mes")["path"].count().to_dict()
    fotos_por_mes = {_MONTH_NAMES.get(int(k), str(k)): int(v) for k, v in sorted(fotos_por_mes_raw.items())}

    return PhotoStats(
        total_fotos=len(df),
        fotos_con_gps=int(df["tiene_gps"].sum()),
        paises_visitados=int(df["pais"].nunique()),
        ciudades_fotografiadas=int(df["ciudad"].nunique()),
        años_activos=int(df["año"].nunique()),
        ciudad_top=ciudad_counts.index[0] if not ciudad_counts.empty else None,
        pais_top=pais_counts.index[0] if not pais_counts.empty else None,
        camara_top=camara_counts.index[0] if not camara_counts.empty else None,
        mes_top=_MONTH_NAMES.get(int(mes_top_num)) if mes_top_num else None,
        año_top=int(año_counts.index[0]) if not año_counts.empty else None,
        fotos_por_año=fotos_por_año,
        fotos_por_mes=fotos_por_mes,
        fotos_por_pais={str(k): int(v) for k, v in pais_counts.head(20).items()},
        fotos_por_camara={str(k): int(v) for k, v in camara_counts.head(10).items()},
    )


def detect_events(df: pd.DataFrame, threshold_multiplier: float = 2.0) -> pd.DataFrame:
    if df.empty or "fecha" not in df.columns:
        return pd.DataFrame()

    daily = df.groupby(df["fecha"].dt.date)["path"].count().reset_index()
    daily.columns = ["fecha", "count"]
    mean = daily["count"].mean()
    std = daily["count"].std()
    daily["z_score"] = (daily["count"] - mean) / std if std > 0 else 0
    daily["es_evento"] = daily["count"] > (mean + threshold_multiplier * std)
    return daily[daily["es_evento"]].sort_values("count", ascending=False)
