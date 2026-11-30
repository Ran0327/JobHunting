from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.legacy import LegacyImport


class LegacyImportRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def exists(self, user_id: UUID, client_request_id: str) -> bool:
        row = await self.session.scalar(
            select(LegacyImport.id).where(
                LegacyImport.user_id == user_id,
                LegacyImport.client_request_id == client_request_id,
            )
        )
        return row is not None

    async def create(
        self,
        *,
        user_id: UUID,
        client_request_id: str,
        source_version: str | None,
    ) -> None:
        self.session.add(
            LegacyImport(
                user_id=user_id,
                client_request_id=client_request_id,
                source_version=source_version,
            )
        )
        await self.session.flush()
