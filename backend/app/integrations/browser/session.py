import asyncio
import json
import secrets
from datetime import UTC, datetime, timedelta
from uuid import UUID

import docker
import httpx

from app.core.errors import ConflictError
from app.integrations.redis.client import redis_client

IMAGE = "zhitu-browser:latest"
NETWORK = "jobhunting_default"
TTL_SECONDS = 30 * 60
MAX_SESSIONS = 2
PORT_START = 6101
PORT_END = 6199
ACTIVE_KEY = "browser:active"


def _session_key(user_id: UUID) -> str:
    return f"browser:session:{user_id}"


def _docker():
    return docker.from_env()


async def _load(user_id: UUID) -> dict | None:
    raw = await redis_client.get(_session_key(user_id))
    return json.loads(raw) if raw else None


async def _save(user_id: UUID, data: dict) -> None:
    await redis_client.set(_session_key(user_id), json.dumps(data), ex=TTL_SECONDS)
    await redis_client.sadd(ACTIVE_KEY, str(user_id))


def _remove_container(container_id: str) -> None:
    try:
        _docker().containers.get(container_id).remove(force=True)
    except docker.errors.NotFound:
        pass
    except Exception:
        pass


async def _remove(user_id: UUID, data: dict | None = None) -> None:
    await redis_client.delete(_session_key(user_id))
    await redis_client.srem(ACTIVE_KEY, str(user_id))
    container_id = (data or {}).get("container_id")
    if container_id:
        await asyncio.to_thread(_remove_container, container_id)


async def _cleanup_expired() -> None:
    for raw_uid in await redis_client.smembers(ACTIVE_KEY):
        try:
            user_id = UUID(raw_uid)
        except ValueError:
            await redis_client.srem(ACTIVE_KEY, raw_uid)
            continue
        data = await _load(user_id)
        if not data:
            await redis_client.srem(ACTIVE_KEY, raw_uid)
            continue
        try:
            expired = datetime.fromisoformat(data["expires_at"]) <= datetime.now(UTC)
        except (KeyError, ValueError):
            expired = True
        if expired:
            await _remove(user_id, data)


async def _alloc_port() -> int:
    used: set[int] = set()
    for raw_uid in await redis_client.smembers(ACTIVE_KEY):
        data = await _load(UUID(raw_uid)) if _is_uuid(raw_uid) else None
        if data:
            used.add(int(data.get("novnc_port", 0)))
    for port in range(PORT_START, PORT_END + 1):
        if port not in used:
            return port
    raise ConflictError("云端浏览器已满，请稍后再试")


def _is_uuid(value: str) -> bool:
    try:
        UUID(value)
        return True
    except ValueError:
        return False


async def _wait_ready(host: str) -> bool:
    deadline = asyncio.get_event_loop().time() + 25
    async with httpx.AsyncClient(timeout=3) as client:
        while asyncio.get_event_loop().time() < deadline:
            try:
                response = await client.get(f"http://{host}:9222/json/version")
                if response.status_code == 200:
                    return True
            except Exception:
                pass
            await asyncio.sleep(1)
    return False


def _run_container(name: str, password: str, port: int):
    client = _docker()
    try:
        stale = client.containers.get(name)
        stale.remove(force=True)
    except docker.errors.NotFound:
        pass
    return client.containers.run(
        IMAGE,
        name=name,
        detach=True,
        remove=False,
        environment={"VNC_PASSWORD": password},
        ports={"6080/tcp": ("127.0.0.1", port)},
        shm_size="1g",
        network=NETWORK,
        tmpfs={"/data": "size=1g"},
    )


async def create_or_get(user_id: UUID) -> dict:
    await _cleanup_expired()
    existing = await _load(user_id)
    if existing:
        return existing

    active = await redis_client.scard(ACTIVE_KEY)
    if active >= MAX_SESSIONS:
        raise ConflictError("云端浏览器已满，请稍后再试")

    port = await _alloc_port()
    password = secrets.token_hex(4)
    name = f"zhitu-user-{str(user_id).replace('-', '')[:10]}"
    container = await asyncio.to_thread(_run_container, name, password, port)
    container.reload()
    networks = container.attrs["NetworkSettings"]["Networks"]
    ip = networks.get(NETWORK, {}).get("IPAddress", "")

    now = datetime.now(UTC)
    data = {
        "container_id": container.id,
        "container_name": name,
        "container_ip": ip,
        "novnc_port": port,
        "password": password,
        "created_at": now.isoformat(),
        "expires_at": (now + timedelta(seconds=TTL_SECONDS)).isoformat(),
    }
    await _save(user_id, data)

    if ip and not await _wait_ready(ip):
        await _remove(user_id, data)
        raise ConflictError("云端浏览器启动超时，请重试")
    return data


async def destroy(user_id: UUID) -> None:
    data = await _load(user_id)
    await _remove(user_id, data)


async def get(user_id: UUID) -> dict | None:
    await _cleanup_expired()
    return await _load(user_id)
