from pathlib import Path

from starlette.concurrency import run_in_threadpool

from app.core.config import get_settings

settings = get_settings()


class LocalFileStorage:
    def __init__(self, root: Path) -> None:
        self.root = root

    def _path(self, key: str) -> Path:
        root = self.root.resolve()
        path = (root / key).resolve()
        if not path.is_relative_to(root):
            raise ValueError("invalid storage key")
        return path

    async def save(self, key: str, data: bytes) -> None:
        path = self._path(key)
        await run_in_threadpool(self._write, path, data)

    async def read(self, key: str) -> bytes:
        path = self._path(key)
        return await run_in_threadpool(path.read_bytes)

    async def delete(self, key: str) -> None:
        path = self._path(key)
        await run_in_threadpool(self._delete, path)

    @staticmethod
    def _write(path: Path, data: bytes) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)

    @staticmethod
    def _delete(path: Path) -> None:
        path.unlink(missing_ok=True)
