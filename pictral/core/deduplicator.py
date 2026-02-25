from __future__ import annotations
import hashlib
from pathlib import Path
from pictral.utils.logger import get_logger

logger = get_logger(__name__)
_CHUNK_SIZE = 65_536


def compute_hash(path: Path, strict: bool = False) -> str:
    h = hashlib.sha256()
    try:
        with open(path, "rb") as f:
            if strict:
                for chunk in iter(lambda: f.read(_CHUNK_SIZE), b""):
                    h.update(chunk)
            else:
                h.update(f.read(_CHUNK_SIZE))
    except OSError as e:
        logger.error("hash_error", path=str(path), error=str(e))
        return ""
    return h.hexdigest()


class Deduplicator:
    def __init__(self, strict: bool = False) -> None:
        self.strict = strict
        self._seen: dict[str, Path] = {}
        self.duplicate_count = 0

    def is_duplicate(self, path: Path) -> bool:
        file_hash = compute_hash(path, self.strict)
        if not file_hash:
            return False
        if file_hash in self._seen:
            logger.debug("duplicate_found", duplicate=str(path), original=str(self._seen[file_hash]))
            self.duplicate_count += 1
            return True
        self._seen[file_hash] = path
        return False

    def register(self, path: Path) -> str:
        file_hash = compute_hash(path, self.strict)
        self._seen[file_hash] = path
        return file_hash

    @property
    def unique_count(self) -> int:
        return len(self._seen)

    def stats(self) -> dict[str, int]:
        return {"unique": self.unique_count, "duplicates": self.duplicate_count}
