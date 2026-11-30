from uuid import UUID

import pytest
from fastapi.testclient import TestClient

from app.api.deps import get_uow
from app.main import app
from app.services import auth_service
from tests.unit.test_auth_service import FakeUnitOfWork


@pytest.fixture
def client() -> TestClient:
    return TestClient(app)


def test_register_sets_http_only_session_cookie(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    uow = FakeUnitOfWork()

    async def override_uow():
        yield uow

    async def fake_hit(*args, **kwargs) -> bool:
        return True

    async def fake_create_session(user_id: UUID) -> str:
        return f"token-{user_id}"

    app.dependency_overrides[get_uow] = override_uow
    monkeypatch.setattr(auth_service.rate_limit, "hit", fake_hit)
    monkeypatch.setattr(auth_service, "create_session", fake_create_session)

    try:
        response = client.post(
            "/api/v1/auth/register",
            json={
                "email": "Lin@Example.com",
                "password": "password123",
                "name": "林晚宁",
            },
        )
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 201
    assert response.json()["user"]["email"] == "lin@example.com"
    assert response.cookies.get("jh_session", "").startswith("token-")
    set_cookie = response.headers["set-cookie"].lower()
    assert "httponly" in set_cookie
    assert "samesite=lax" in set_cookie
