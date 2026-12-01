import pytest

from tickets.errors import TicketNotFoundError
from repository.memory.ticket_repository import MemoryTicketRepository
from tickets.service import TicketService


async def test_create_ticket_rejects_unknown_requester() -> None:
    repository = MemoryTicketRepository()
    service = TicketService(repository, repository)

    with pytest.raises(TicketNotFoundError):
        await service.create_ticket(
            "Printer",
            "Offline",
            "missing-user",
        )