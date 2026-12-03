import inspect
import re
from collections.abc import AsyncIterator
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.exc import SQLAlchemyError

from config import config
from repository.memory.ticket_repository import MemoryTicketRepository
from repository.postgres.database import get_db_session
from repository.postgres.ticket_repository import PostgresTicketRepository
from tickets.dependencies import get_ticket_service, get_user_service
from tickets.main import app
from tickets.models import Ticket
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


async def test_v1_health_and_request_correlation(client: AsyncClient) -> None:
    response = await client.get("/v1/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
    assert response.headers["x-request-id"]


async def test_ui_requires_the_configured_token(client: AsyncClient) -> None:
    response = await client.get("/ui")

    assert response.status_code == 401
    assert response.headers["www-authenticate"].startswith("Basic")


async def test_ui_can_create_and_list_a_ticket(client: AsyncClient) -> None:
    auth = ("operator", "test-token")
    dashboard = await client.get("/ui", auth=auth)
    csrf_match = re.search(
        r'name="csrf_token" value="([a-f0-9]{64})"',
        dashboard.text,
    )
    assert csrf_match is not None
    csrf_token = csrf_match.group(1)
    user_response = await client.post(
        "/ui/users",
        data={
            "user_id": "user-1",
            "name": "Ada",
            "email": "ada@example.com",
            "csrf_token": csrf_token,
        },
        auth=auth,
    )
    ticket_response = await client.post(
        "/ui/tickets",
        data={
            "title": "Printer",
            "description": "Printer is offline",
            "requester_id": "user-1",
            "csrf_token": csrf_token,
        },
        auth=auth,
    )
    dashboard_response = await client.get("/ui", auth=auth)

    assert user_response.status_code == 303
    assert ticket_response.status_code == 303
    assert dashboard_response.status_code == 200
    assert "Printer" in dashboard_response.text
    assert "open" in dashboard_response.text


@pytest.mark.parametrize(
    ("database_error", "expected_status"),
    [(None, 200), (SQLAlchemyError("database unavailable"), 503)],
)
async def test_readiness_checks_postgres(
    client: AsyncClient,
    monkeypatch: pytest.MonkeyPatch,
    database_error: SQLAlchemyError | None,
    expected_status: int,
) -> None:
    monkeypatch.setattr(config, "repository_provider", "postgres")
    session = SimpleNamespace(execute=AsyncMock())
    session.execute.side_effect = database_error

    async def override_db_session() -> AsyncIterator[SimpleNamespace]:
        yield session

    monkeypatch.setitem(
        app.dependency_overrides,
        get_db_session,
        override_db_session,
    )

    response = await client.get("/status/ready")

    assert response.status_code == expected_status
    session.execute.assert_awaited_once()
    if expected_status == 503:
        assert response.json()["message"] == "Database unavailable"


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
    body = response.json()
    assert body["code"] == "INTERNAL_SERVER_ERROR"
    assert body["message"] == "Internal server error"
    assert body["request_id"]
    assert "password" not in response.text
