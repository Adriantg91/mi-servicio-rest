from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from tickets.errors import (
    TicketNotFoundError,
    UserConflictError,
    UserNotFoundError,
)
from tickets.models import Ticket, TicketStatus, User
from tickets.ports import TicketRepository, UserReader, UserWriter
from repository.postgres.orm_models import TicketRecord, UserRecord


class PostgresTicketRepository(TicketRepository, UserReader, UserWriter):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def list_tickets(self) -> list[Ticket]:
        result = await self._session.scalars(
            select(TicketRecord).order_by(TicketRecord.id)
        )
        return [self._ticket_to_domain(record) for record in result]

    async def create_ticket(self, ticket: Ticket) -> Ticket:
        record = TicketRecord(
            id=ticket.id,
            title=ticket.title,
            description=ticket.description,
            requester_id=ticket.requester_id,
            status=ticket.status.value,
            technician_id=ticket.technician_id,
            response=ticket.response,
        )
        self._session.add(record)
        await self._commit()
        return ticket

    async def get_ticket(self, ticket_id: str) -> Ticket:
        record = await self._session.get(TicketRecord, ticket_id)
        if record is None:
            raise TicketNotFoundError()
        return self._ticket_to_domain(record)

    async def save_ticket(self, ticket: Ticket) -> Ticket:
        record = await self._session.get(TicketRecord, ticket.id)
        if record is None:
            raise TicketNotFoundError()
        record.title = ticket.title
        record.description = ticket.description
        record.requester_id = ticket.requester_id
        record.status = ticket.status.value
        record.technician_id = ticket.technician_id
        record.response = ticket.response
        await self._commit()
        return ticket

    async def delete_ticket(self, ticket_id: str) -> str:
        record = await self._session.get(TicketRecord, ticket_id)
        if record is None:
            raise TicketNotFoundError()
        await self._session.delete(record)
        await self._commit()
        return ticket_id

    async def create_user(self, user: User) -> User:
        record = UserRecord(id=user.id, name=user.name, email=user.email)
        self._session.add(record)
        try:
            await self._commit()
        except IntegrityError as exc:
            raise UserConflictError() from exc
        return user

    async def update_user(self, user: User) -> User:
        record = await self._session.get(UserRecord, user.id)
        if record is None:
            raise UserNotFoundError()
        record.name = user.name
        record.email = user.email
        await self._commit()
        return user

    async def update_email(self, user_id: str, email: str) -> User:
        record = await self._session.get(UserRecord, user_id)
        if record is None:
            raise UserNotFoundError()
        record.email = email.strip()
        await self._commit()
        return self._user_to_domain(record)

    async def user_exists(self, user_id: str) -> bool:
        return await self._session.get(UserRecord, user_id) is not None

    async def _commit(self) -> None:
        try:
            await self._session.commit()
        except Exception:
            await self._session.rollback()
            raise

    @staticmethod
    def _ticket_to_domain(record: TicketRecord) -> Ticket:
        return Ticket(
            ticket_id=record.id,
            title=record.title,
            description=record.description,
            requester_id=record.requester_id,
            status=TicketStatus(record.status),
            technician_id=record.technician_id,
            response=record.response,
        )

    @staticmethod
    def _user_to_domain(record: UserRecord) -> User:
        return User(user_id=record.id, name=record.name, email=record.email)