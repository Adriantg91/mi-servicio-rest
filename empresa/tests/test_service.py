import pytest

from repository.memory.ticket_repository import MemoryTicketRepository
from tickets.errors import TicketConflictError, TicketNotFoundError
from tickets.models import TicketStatus, User
from tickets.service import TicketService, UserService


async def test_create_ticket_rejects_unknown_requester() -> None:
    repository = MemoryTicketRepository()
    service = TicketService(repository, repository)

    with pytest.raises(TicketNotFoundError):
        await service.create_ticket(
            "Printer",
            "Offline",
            "missing-user",
        )


async def test_create_ticket_persists_ticket_for_known_requester() -> None:
    repository = MemoryTicketRepository()
    await repository.create_user(User("user-1", "Ada", "ada@example.com"))
    service = TicketService(repository, repository)

    created = await service.create_ticket("Printer", "Offline", "user-1")

    assert created.requester_id == "user-1"
    assert created.status is TicketStatus.OPEN
    assert await service.get_ticket(created.id) is created


async def test_list_and_delete_ticket() -> None:
    repository = MemoryTicketRepository()
    await repository.create_user(User("user-1", "Ada", "ada@example.com"))
    service = TicketService(repository, repository)
    created = await service.create_ticket("Printer", "Offline", "user-1")

    assert await service.list_tickets() == [created]
    assert await service.delete_ticket(created.id) == created.id

    with pytest.raises(TicketNotFoundError):
        await service.get_ticket(created.id)


async def test_assign_ticket_saves_in_progress_status() -> None:
    repository = MemoryTicketRepository()
    await repository.create_user(User("user-1", "Ada", "ada@example.com"))
    service = TicketService(repository, repository)
    created = await service.create_ticket("Printer", "Offline", "user-1")

    assigned = await service.assign_ticket(created.id, "tech-1", "  Investigating  ")

    assert assigned.status is TicketStatus.IN_PROGRESS
    assert assigned.technician_id == "tech-1"
    assert assigned.response == "Investigating"


async def test_assign_ticket_rejects_closed_ticket_before_save() -> None:
    repository = MemoryTicketRepository()
    await repository.create_user(User("user-1", "Ada", "ada@example.com"))
    service = TicketService(repository, repository)
    created = await service.create_ticket("Printer", "Offline", "user-1")
    created.change_status(TicketStatus.CLOSED)

    with pytest.raises(TicketConflictError):
        await service.assign_ticket(created.id, "tech-1", "Investigating")


async def test_update_status_persists_resolved_ticket() -> None:
    repository = MemoryTicketRepository()
    await repository.create_user(User("user-1", "Ada", "ada@example.com"))
    service = TicketService(repository, repository)
    created = await service.create_ticket("Printer", "Offline", "user-1")

    updated = await service.update_status(
        created.id,
        TicketStatus.RESOLVED,
        "  Fixed  ",
    )

    assert updated.status is TicketStatus.RESOLVED
    assert updated.response == "Fixed"


async def test_update_status_rejects_open_without_response() -> None:
    repository = MemoryTicketRepository()
    await repository.create_user(User("user-1", "Ada", "ada@example.com"))
    service = TicketService(repository, repository)
    created = await service.create_ticket("Printer", "Offline", "user-1")

    with pytest.raises(TicketConflictError):
        await service.update_status(created.id, TicketStatus.OPEN, None)


async def test_user_service_create_update_and_email() -> None:
    repository = MemoryTicketRepository()
    service = UserService(repository)

    created = await service.create_user("user-1", "  Ada  ", "  ada@example.com  ")
    replaced = await service.update_user(
        "user-1",
        " Ada Lovelace ",
        " ada2@example.com ",
    )
    emailed = await service.update_email("user-1", " ada3@example.com ")

    assert created.name == "Ada"
    assert replaced.name == "Ada Lovelace"
    assert emailed.email == "ada3@example.com"
