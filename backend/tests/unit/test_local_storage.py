from pathlib import Path

import pytest

from app.integrations.storage.local import LocalFileStorage


@pytest.mark.asyncio
async def test_local_storage_roundtrip(tmp_path: Path) -> None:
    storage = LocalFileStorage(tmp_path)

    await storage.save("u/1/avatar/2026/11/a.png", b"hello")
    assert await storage.read("u/1/avatar/2026/11/a.png") == b"hello"

    await storage.delete("u/1/avatar/2026/11/a.png")
    with pytest.raises(FileNotFoundError):
        await storage.read("u/1/avatar/2026/11/a.png")


@pytest.mark.asyncio
async def test_local_storage_rejects_path_traversal(tmp_path: Path) -> None:
    storage = LocalFileStorage(tmp_path)

    with pytest.raises(ValueError):
        await storage.save("../outside.txt", b"bad")
