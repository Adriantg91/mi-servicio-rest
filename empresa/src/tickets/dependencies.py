from fastapi import Request

from repository.memory.ticket_repository import MemoryTicketRepository
from tickets.service import TicketService, UserService


async def get_ticket_service(request: Request) -> TicketService:
    repository: MemoryTicketRepository = request.app.state.ticket_repository
    return TicketService(repository, repository)


async def get_user_service(request: Request) -> UserService:
    repository: MemoryTicketRepository = request.app.state.ticket_repository
    return UserService(repository)