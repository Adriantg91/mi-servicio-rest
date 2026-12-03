from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from config import config
from repository.factory import create_repository
from repository.postgres.database import get_db_session
from tickets.service import TicketService, UserService


async def get_ticket_service(
    request: Request,
    session: Annotated[AsyncSession | None, Depends(get_db_session)],
) -> TicketService:
    if config.repository_provider == "memory":
        repository = request.app.state.ticket_repository
    else:
        repository = create_repository(config, session)
    return TicketService(repository, repository)


async def get_user_service(
    request: Request,
    session: Annotated[AsyncSession | None, Depends(get_db_session)],
) -> UserService:
    if config.repository_provider == "memory":
        repository = request.app.state.ticket_repository
    else:
        repository = create_repository(config, session)
    return UserService(repository)