from __future__ import annotations
from collections.abc import Generator
from pathlib import Path

from pictral.config import settings
from pictral.exceptions import PictralError
from pictral.utils.logger import get_logger

logger = get_logger(__name__)


class FolderScanner:
    def __init__(self, extensions: frozenset[str] | None = None) -> None:
        self.extensions = extensions or settings.supported_extensions

    def scan(self, roots: list[str | Path]) -> Generator[Path, None, None]:
        validated_roots = self._validate_roots(roots)
        seen_paths: set[Path] = set()

        for root in validated_roots:
            logger.info("scanning_folder", path=str(root))
            count = 0
            for path in self._walk(root):
                if path not in seen_paths:
                    seen_paths.add(path)
                    count += 1
                    yield path
            logger.info("scan_complete", path=str(root), found=count)

    def count(self, roots: list[str | Path]) -> int:
        return sum(1 for _ in self.scan(roots))

    def _walk(self, root: Path) -> Generator[Path, None, None]:
        try:
            for entry in root.rglob("*"):
                if entry.is_file() and entry.suffix.lower() in self.extensions:
                    if not any(part.startswith(".") for part in entry.parts):
                        yield entry
        except PermissionError as e:
            logger.warning("permission_denied", path=str(root), error=str(e))
        except OSError as e:
            logger.error("os_error_scanning", path=str(root), error=str(e))

    @staticmethod
    def _validate_roots(roots: list[str | Path]) -> list[Path]:
        validated = []
        for r in roots:
            p = Path(r)
            if not p.exists():
                logger.warning("path_not_found", path=str(p))
            elif not p.is_dir():
                logger.warning("not_a_directory", path=str(p))
            else:
                validated.append(p)
        if not validated:
            raise PictralError("No valid root directories found.")
        return validated
