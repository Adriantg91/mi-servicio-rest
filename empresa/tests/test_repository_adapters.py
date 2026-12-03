from contextlib import asynccontextmanager
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest
from sqlalchemy.exc import IntegrityError

from config import AppConfig
from repository import factory
from repository.memory.ticket_repository import MemoryTicketRepository
from repository.postgres import database
from repository.postgres.orm_models import TicketRecord, UserRecord
from repository.postgres.ticket_repository import PostgresTicketRepository
from tickets import dependencies
from tickets.errors import (
    TicketNotFoundError,
    UserConflictError,
    UserNotFoundError,
)
from tickets.models import Ticket, TicketStatus, User


def make_session() -> MagicMock:
    session = MagicMock()
    session.commit = AsyncMock()
    session.delete = AsyncMock()
    session.get = AsyncMock()
    session.rollback = AsyncMock()
    session.scalars = AsyncMock()
    return session


def make_ticket_record() -> TicketRecord:
    return TicketRecord(
        id="ticket-1",
        title="Printer",
        description="Offline",
        requester_id="user-1",
        status="open",
        technician_id=None,
        response=None,
    )


def make_user_record() -> UserRecord:
    return UserRecord(id="user-1", name="Ada", email="ada@example.com")


def test_repository_factory_selects_configured_provider() -> None:
    memory_config = AppConfig(repository_provider="memory")
    memory_repository = factory.create_repository(memory_config)
    assert isinstance(memory_repository, MemoryTicketRepository)

    session = make_session()
    postgres_config = AppConfig(repository_provider="postgres")
    postgres_repository = factory.create_repository(
        postgres_config,
        session,
    )
    assert isinstance(postgres_repository, PostgresTicketRepository)
    assert postgres_repository._session is session


def test_repository_factory_rejects_invalid_configuration() -> None:
    with pytest.raises(RuntimeError, match="active database session"):
        factory.create_repository(AppConfig(repository_provider="postgres"))

    invalid_config = AppConfig.model_construct(repository_provider="sqlite")
    with pytest.raises(ValueError, match="Unknown repository provider"):
        factory.create_repository(invalid_config)


async def test_service_dependencies_use_memory_repository(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repository = MemoryTicketRepository()
    request = SimpleNamespace(
        app=SimpleNamespace(
            state=SimpleNamespace(ticket_repository=repository),
        ),
    )
    monkeypatch.setattr(dependencies.config, "repository_provider", "memory")

    ticket_service = await dependencies.get_ticket_service(request, None)
    user_service = await dependencies.get_user_service(request, None)

    assert ticket_service._ticket_repository is repository
    assert user_service._user_writer is repository


async def test_service_dependencies_use_postgres_repository(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    request = SimpleNamespace(app=SimpleNamespace(state=SimpleNamespace()))
    session = make_session()
    monkeypatch.setattr(dependencies.config, "repository_provider", "postgres")

    ticket_service = await dependencies.get_ticket_service(request, session)
    user_service = await dependencies.get_user_service(request, session)

    assert isinstance(
        ticket_service._ticket_repository,
        PostgresTicketRepository,
    )
    assert ticket_service._ticket_repository._session is session
    assert isinstance(user_service._user_writer, PostgresTicketRepository)
    assert user_service._user_writer._session is session


def test_database_engine_and_session_factory_use_expected_options(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    engine = object()
    create_engine = MagicMock(return_value=engine)
    monkeypatch.setattr(database, "create_async_engine", create_engine)

    assert database.create_database_engine("postgresql+asyncpg://db") is engine
    create_engine.assert_called_once_with(
        "postgresql+asyncpg://db",
        pool_pre_ping=True,
    )

    session_factory = object()
    make_factory = MagicMock(return_value=session_factory)
    monkeypatch.setattr(database, "async_sessionmaker", make_factory)

    assert database.create_session_factory(engine) is session_factory
    make_factory.assert_called_once_with(engine, expire_on_commit=False)


async def test_get_db_session_yields_none_without_configured_factory() -> None:
    request = SimpleNamespace(
        app=SimpleNamespace(state=SimpleNamespace()),
    )

    sessions = [session async for session in database.get_db_session(request)]

    assert sessions == [None]


async def test_get_db_session_opens_and_yields_session() -> None:
    session = make_session()

    @asynccontextmanager
    async def open_session():
        yield session

    session_factory = MagicMock(return_value=open_session())
    request = SimpleNamespace(
        app=SimpleNamespace(
            state=SimpleNamespace(session_factory=session_factory),
        ),
    )

    sessions = [value async for value in database.get_db_session(request)]

    assert sessions == [session]
    session_factory.assert_called_once_with()


async def test_postgres_repository_lists_and_creates_tickets() -> None:
    session = make_session()
    record = make_ticket_record()
    session.scalars.return_value = [record]
    repository = PostgresTicketRepository(session)

    tickets = await repository.list_tickets()

    assert len(tickets) == 1
    assert tickets[0].id == "ticket-1"
    session.scalars.assert_awaited_once()

    ticket = Ticket("ticket-2", "Keyboard", "Broken", "user-1")
    assert await repository.create_ticket(ticket) is ticket
    added_record = session.add.call_args.args[0]
    assert isinstance(added_record, TicketRecord)
    assert added_record.id == ticket.id
    session.commit.assert_awaited_once()


async def test_postgres_repository_gets_and_saves_tickets() -> None:
    session = make_session()
    record = make_ticket_record()
    session.get.return_value = record
    repository = PostgresTicketRepository(session)

    ticket = await repository.get_ticket("ticket-1")
    assert ticket.title == "Printer"

    changed = Ticket(
        "ticket-1",
        "Keyboard",
        "Broken",
        "user-2",
        status=TicketStatus.IN_PROGRESS,
        technician_id="tech-1",
        response="Investigating",
    )
    assert await repository.save_ticket(changed) is changed
    assert record.title == "Keyboard"
    assert record.description == "Broken"
    assert record.requester_id == "user-2"
    assert record.status == "in_progress"
    assert record.technician_id == "tech-1"
    assert record.response == "Investigating"
    assert session.commit.await_count == 1


@pytest.mark.parametrize("operation", ["get", "save", "delete"])
async def test_postgres_repository_rejects_missing_ticket(
    operation: str,
) -> None:
    session = make_session()
    session.get.return_value = None
    repository = PostgresTicketRepository(session)

    with pytest.raises(TicketNotFoundError):
        if operation == "get":
            await repository.get_ticket("missing")
        elif operation == "save":
            await repository.save_ticket(
                Ticket("missing", "Title", "Description", "user-1")
            )
        else:
            await repository.delete_ticket("missing")


async def test_postgres_repository_deletes_ticket() -> None:
    session = make_session()
    record = make_ticket_record()
    session.get.return_value = record
    repository = PostgresTicketRepository(session)

    assert await repository.delete_ticket("ticket-1") == "ticket-1"

    session.delete.assert_awaited_once_with(record)
    session.commit.assert_awaited_once()


async def test_postgres_repository_creates_user_and_maps_conflict() -> None:
    session = make_session()
    repository = PostgresTicketRepository(session)
    user = User("user-1", "Ada", "ada@example.com")

    assert await repository.create_user(user) is user
    assert isinstance(session.add.call_args.args[0], UserRecord)

    session.commit.side_effect = IntegrityError(
        "insert",
        {},
        Exception("duplicate"),
    )
    with pytest.raises(UserConflictError):
        await repository.create_user(user)
    session.rollback.assert_awaited_once()


async def test_postgres_repository_updates_users_and_email() -> None:
    session = make_session()
    record = make_user_record()
    session.get.return_value = record
    repository = PostgresTicketRepository(session)

    user = User("user-1", "Ada Lovelace", "ada2@example.com")
    assert await repository.update_user(user) is user
    assert record.name == "Ada Lovelace"
    assert record.email == "ada2@example.com"

    updated = await repository.update_email("user-1", " new@example.com ")
    assert updated.email == "new@example.com"
    assert record.email == "new@example.com"
    assert session.commit.await_count == 2


@pytest.mark.parametrize("operation", ["update_user", "update_email"])
async def test_postgres_repository_rejects_missing_user(
    operation: str,
) -> None:
    session = make_session()
    session.get.return_value = None
    repository = PostgresTicketRepository(session)

    with pytest.raises(UserNotFoundError):
        if operation == "update_user":
            await repository.update_user(
                User("missing", "Ada", "ada@example.com")
            )
        else:
            await repository.update_email("missing", "ada@example.com")


@pytest.mark.parametrize(
    ("record", "expected"),
    [(make_user_record(), True), (None, False)],
)
async def test_postgres_repository_checks_user_existence(
    record: UserRecord | None,
    expected: bool,
) -> None:
    session = make_session()
    session.get.return_value = record
    repository = PostgresTicketRepository(session)

    assert await repository.user_exists("user-1") is expected


async def test_postgres_repository_rolls_back_commit_failure() -> None:
    session = make_session()
    session.commit.side_effect = RuntimeError("database unavailable")
    repository = PostgresTicketRepository(session)

    with pytest.raises(RuntimeError, match="database unavailable"):
        await repository.create_ticket(
            Ticket("ticket-1", "Printer", "Offline", "user-1")
        )

    session.rollback.assert_awaited_once()
