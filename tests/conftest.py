from __future__ import annotations
from pathlib import Path
import pytest
from PIL import Image
import piexif


@pytest.fixture
def sample_jpeg_no_gps(tmp_path: Path) -> Path:
    img = Image.new("RGB", (100, 100), color=(128, 128, 128))
    path = tmp_path / "no_gps.jpg"
    img.save(path, format="JPEG")
    return path


@pytest.fixture
def sample_jpeg_with_gps(tmp_path: Path) -> Path:
    img = Image.new("RGB", (100, 100), color=(200, 150, 100))
    gps_ifd = {
        piexif.GPSIFD.GPSLatitudeRef: b"N",
        piexif.GPSIFD.GPSLatitude: [(40, 1), (42, 1), (4608, 100)],
        piexif.GPSIFD.GPSLongitudeRef: b"W",
        piexif.GPSIFD.GPSLongitude: [(74, 1), (0, 1), (2160, 100)],
    }
    exif_ifd = {piexif.ExifIFD.DateTimeOriginal: b"2023:06:15 14:30:00"}
    image_ifd = {piexif.ImageIFD.Make: b"Apple", piexif.ImageIFD.Model: b"iPhone 14 Pro"}
    exif_bytes = piexif.dump({"GPS": gps_ifd, "Exif": exif_ifd, "0th": image_ifd})
    path = tmp_path / "with_gps.jpg"
    img.save(path, format="JPEG", exif=exif_bytes)
    return path


@pytest.fixture
def sample_dataframe():
    import pandas as pd
    return pd.DataFrame({
        "path": [f"/fotos/img_{i}.jpg" for i in range(20)],
        "hash": [f"hash{i:04d}" for i in range(20)],
        "fecha": pd.date_range("2022-01-01", periods=20, freq="ME"),
        "año": [2022] * 10 + [2023] * 10,
        "mes": list(range(1, 11)) * 2,
        "lat": [40.71 + i * 0.01 for i in range(10)] + [48.85] * 10,
        "lon": [-74.01 + i * 0.01 for i in range(10)] + [2.35] * 10,
        "tiene_gps": [True] * 18 + [False] * 2,
        "ciudad": ["New York"] * 10 + ["Paris"] * 10,
        "pais": ["United States"] * 10 + ["France"] * 10,
        "camara": ["Apple iPhone 14 Pro"] * 12 + ["Samsung Galaxy S23"] * 8,
        "cluster_id": [0] * 10 + [1] * 10,
        "trip_id": [0] * 10 + [1] * 10,
        "gps_source": ["exif"] * 18 + ["none"] * 2,
    })
