from sqlalchemy.ext.asyncio import AsyncSession

from config import AppConfig
from repository.memory.ticket_repository import MemoryTicketRepository
from repository.postgres.ticket_repository import PostgresTicketRepository


def create_repository(
    config: AppConfig,
    session: AsyncSession | None = None,
) -> MemoryTicketRepository | PostgresTicketRepository:
    """Create the configured repository implementation."""
    if config.repository_provider == "memory":
        return MemoryTicketRepository()
    if config.repository_provider == "postgres":
        if session is None:
            raise RuntimeError("PostgreSQL requires an active database session")
        return PostgresTicketRepository(session)
    raise ValueError("Unknown repository provider")
