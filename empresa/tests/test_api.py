import inspect
from collections.abc import AsyncIterator

import pytest
from httpx import ASGITransport, AsyncClient

from tickets.dependencies import get_ticket_service, get_user_service
from repository.postgres.ticket_repository import PostgresTicketRepository
from tickets.main import app
from tickets.models import Ticket
from repository.memory.ticket_repository import MemoryTicketRepository
from tickets.service import TicketService, UserService


@pytest.fixture
def memory_repository() -> MemoryTicketRepository:
    return MemoryTicketRepository()


@pytest.fixture
def ticket_service(
    memory_repository: MemoryTicketRepository,
    monkeypatch: pytest.MonkeyPatch,
) -> TicketService:
    monkeypatch.setenv("TICKET_API_TOKENS", "test-token")
    return TicketService(memory_repository, memory_repository)


@pytest.fixture
def user_service(memory_repository: MemoryTicketRepository) -> UserService:
    return UserService(memory_repository)


@pytest.fixture
async def client(
    ticket_service: TicketService,
    user_service: UserService,
    monkeypatch: pytest.MonkeyPatch,
) -> AsyncIterator[AsyncClient]:
    async def override_ticket_service() -> TicketService:
        return ticket_service

    monkeypatch.setitem(
        app.dependency_overrides,
        get_ticket_service,
        override_ticket_service,
    )

    async def override_user_service() -> UserService:
        return user_service

    monkeypatch.setitem(
        app.dependency_overrides,
        get_user_service,
        override_user_service,
    )
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as async_client:
        yield async_client


headers = {"Authorization": "Bearer test-token"}


def test_repository_implementations_are_concrete() -> None:
    assert not inspect.isabstract(MemoryTicketRepository)
    assert not inspect.isabstract(PostgresTicketRepository)


async def test_create_ticket_requires_authentication(
    client: AsyncClient,
) -> None:
    response = await client.post("/tickets", json={})
    assert response.status_code == 401


async def test_create_ticket_returns_201_and_incomplete_returns_422(
    client: AsyncClient,
) -> None:
    await client.post(
        "/users/user-1",
        json={"name": "Ada", "email": "ada@example.com"},
        headers=headers,
    )
    incomplete = await client.post(
        "/tickets",
        json={"title": "Printer"},
        headers=headers,
    )
    assert incomplete.status_code == 422

    created = await client.post(
        "/tickets",
        json={
            "title": "Printer",
            "description": "Printer is offline",
            "requester_id": "user-1",
        },
        headers=headers,
    )
    assert created.status_code == 201
    assert created.json()["status"] == "open"
    assert created.headers["location"] == f"/tickets/{created.json()['id']}"
    assert set(created.json()) == {
        "id",
        "title",
        "description",
        "requester_id",
        "status",
        "technician_id",
        "response",
    }


async def test_only_open_ticket_can_be_assigned_and_open_must_have_response(
    client: AsyncClient,
) -> None:
    await client.post(
        "/users/user-1",
        json={"name": "Ada", "email": "ada@example.com"},
        headers=headers,
    )
    created = await client.post(
        "/tickets",
        json={
            "title": "Printer",
            "description": "Printer is offline",
            "requester_id": "user-1",
        },
        headers=headers,
    )
    ticket_id = created.json()["id"]

    assigned = await client.patch(
        f"/tickets/{ticket_id}/assign",
        json={"technician_id": "tech-1", "response": "Investigating"},
        headers=headers,
    )
    assert assigned.status_code == 200
    assert assigned.json()["status"] == "in_progress"

    repeated = await client.patch(
        f"/tickets/{ticket_id}/assign",
        json={"technician_id": "tech-2", "response": "Duplicate"},
        headers=headers,
    )
    assert repeated.status_code == 409


async def test_open_status_requires_a_response(client: AsyncClient) -> None:
    await client.post(
        "/users/user-1",
        json={"name": "Ada", "email": "ada@example.com"},
        headers=headers,
    )
    created = await client.post(
        "/tickets",
        json={
            "title": "Printer",
            "description": "Printer is offline",
            "requester_id": "user-1",
        },
        headers=headers,
    )
    ticket_id = created.json()["id"]

    response = await client.patch(
        f"/tickets/{ticket_id}/status",
        json={"status": "open"},
        headers=headers,
    )
    assert response.status_code == 409


async def test_user_email_patch_and_full_put(client: AsyncClient) -> None:
    created = await client.post(
        "/users/user-1",
        json={"name": "Ada", "email": "ada@example.com"},
        headers=headers,
    )
    assert created.status_code == 201
    assert created.headers["location"] == "/users/user-1"

    patched = await client.patch(
        "/users/user-1/email",
        json={"email": "ada2@example.com"},
        headers=headers,
    )
    assert patched.status_code == 200
    assert patched.json()["email"] == "ada2@example.com"

    replaced = await client.put(
        "/users/user-1",
        json={"name": "Ada Lovelace", "email": "ada3@example.com"},
        headers=headers,
    )
    assert replaced.status_code == 200
    assert replaced.json()["name"] == "Ada Lovelace"


async def test_create_existing_user_conflicts(client: AsyncClient) -> None:
    payload = {"name": "Ada", "email": "ada@example.com"}
    first = await client.post("/users/user-1", json=payload, headers=headers)
    duplicate = await client.post("/users/user-1", json=payload, headers=headers)

    assert first.status_code == 201
    assert duplicate.status_code == 409


async def test_update_missing_user_returns_404(client: AsyncClient) -> None:
    response = await client.put(
        "/users/missing",
        json={"name": "Ada", "email": "ada@example.com"},
        headers=headers,
    )

    assert response.status_code == 404


async def test_unexpected_error_returns_sanitized_500(
    ticket_service: TicketService,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def fail_list_tickets() -> list[Ticket]:
        raise RuntimeError("database password leaked")

    async def override_ticket_service() -> TicketService:
        return ticket_service

    monkeypatch.setattr(ticket_service, "list_tickets", fail_list_tickets)
    monkeypatch.setitem(
        app.dependency_overrides,
        get_ticket_service,
        override_ticket_service,
    )

    async with AsyncClient(
        transport=ASGITransport(app=app, raise_app_exceptions=False),
        base_url="http://test",
    ) as error_client:
        response = await error_client.get("/tickets", headers=headers)

    assert response.status_code == 500
    assert response.json() == {
        "code": "INTERNAL_SERVER_ERROR",
        "message": "Internal server error",
        "request_id": None,
    }
    assert "password" not in response.text