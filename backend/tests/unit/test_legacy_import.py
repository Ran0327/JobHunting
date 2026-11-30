from datetime import date, time
from uuid import uuid4

import pytest

from app.core.errors import ConflictError
from app.schemas.legacy import LegacyStateIn
from app.services.legacy_import_service import (
    LegacyImportServiceD,
    _parse_date,
    _parse_time,
)


class FakeLegacyImportRepository:
    async def exists(self, user_id, client_request_id):
        return True


class FakeUnitOfWork:
    def __init__(self) -> None:
        self.legacy_imports = FakeLegacyImportRepository()


@pytest.mark.asyncio
async def test_duplicate_legacy_import_is_rejected() -> None:
    service = LegacyImportServiceD(FakeUnitOfWork())
    payload = LegacyStateIn(clientRequestId="req-1")

    with pytest.raises(ConflictError):
        await service.import_state(user_id=uuid4(), payload=payload)


def test_legacy_date_and_time_parsing() -> None:
    assert _parse_date("2026-11-20") == date(2026, 11, 20)
    assert _parse_date("11 月 20 日") is None
    assert _parse_time("14:30") == time(14, 30)
    assert _parse_time("") is None
