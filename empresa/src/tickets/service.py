from uuid import uuid4

from tickets.errors import TicketNotFoundError
from tickets.models import Ticket, TicketStatus, User
from tickets.ports import TicketRepository, UserReader, UserWriter


class TicketService:
    def __init__(
        self,
        ticket_repository: TicketRepository,
        user_reader: UserReader,
    ) -> None:
        self._ticket_repository = ticket_repository
        self._user_reader = user_reader

    async def create_ticket(
        self, title: str, description: str, requester_id: str
    ) -> Ticket:
        if not await self._user_reader.user_exists(requester_id):
            raise TicketNotFoundError()
        ticket = Ticket(
            str(uuid4()),
            title,
            description,
            requester_id,
        )
        return await self._ticket_repository.create_ticket(ticket)

    async def list_tickets(self) -> list[Ticket]:
        return await self._ticket_repository.list_tickets()

    async def get_ticket(self, ticket_id: str) -> Ticket:
        return await self._ticket_repository.get_ticket(ticket_id)

    async def assign_ticket(
        self, ticket_id: str, technician_id: str, response: str
    ) -> Ticket:
        ticket = await self._ticket_repository.get_ticket(ticket_id)
        ticket.assign(technician_id, response)
        return await self._ticket_repository.save_ticket(ticket)

    async def update_status(
        self,
        ticket_id: str,
        status: TicketStatus,
        response: str | None,
    ) -> Ticket:
        ticket = await self._ticket_repository.get_ticket(ticket_id)
        ticket.change_status(status, response)
        return await self._ticket_repository.save_ticket(ticket)

    async def delete_ticket(self, ticket_id: str) -> str:
        return await self._ticket_repository.delete_ticket(ticket_id)

class UserService:
    def __init__(self, user_writer: UserWriter) -> None:
        self._user_writer = user_writer

    async def create_user(
        self, user_id: str, name: str, email: str
    ) -> User:
        user = User(user_id, name.strip(), email.strip())
        return await self._user_writer.create_user(user)

    async def update_user(
        self, user_id: str, name: str, email: str
    ) -> User:
        user = User(user_id, name.strip(), email.strip())
        return await self._user_writer.update_user(user)

    async def update_email(self, user_id: str, email: str) -> User:
        return await self._user_writer.update_email(user_id, email)
