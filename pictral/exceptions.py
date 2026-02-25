class PictralError(Exception):
    """Base exception del sistema."""


class ExtractionError(PictralError):
    def __init__(self, path: str, reason: str) -> None:
        self.path = path
        self.reason = reason
        super().__init__(f"Cannot extract metadata from '{path}': {reason}")


class GeoConversionError(PictralError):
    pass


class StorageError(PictralError):
    pass


class GeocodingError(PictralError):
    pass


class ClusteringError(PictralError):
    pass


class UnsupportedFormatError(PictralError):
    def __init__(self, extension: str) -> None:
        super().__init__(f"Unsupported image format: '{extension}'")
