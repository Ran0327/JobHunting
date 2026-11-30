from functools import lru_cache

from app.core.config import get_settings
from app.integrations.storage.base import FileStorage
from app.integrations.storage.local import LocalFileStorage

settings = get_settings()


@lru_cache
def get_storage() -> FileStorage:
    if settings.storage_backend == "local":
        return LocalFileStorage(settings.upload_dir)
    raise RuntimeError(f"unsupported storage backend: {settings.storage_backend}")
