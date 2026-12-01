from tickets.errors import (
    TicketNotFoundError,
    UserConflictError,
    UserNotFoundError,
)
from tickets.models import Ticket, User
from tickets.ports import TicketRepository, UserReader, UserWriter


class MemoryTicketRepository(TicketRepository, UserReader, UserWriter):
    def __init__(self) -> None:
        self._tickets: dict[str, Ticket] = {}
        self._users: dict[str, User] = {}

    async def list_tickets(self) -> list[Ticket]:
        return list(self._tickets.values())

    async def create_ticket(self, ticket: Ticket) -> Ticket:
        self._tickets[ticket.id] = ticket
        return ticket

    async def get_ticket(self, ticket_id: str) -> Ticket:
        ticket = self._tickets.get(ticket_id)
        if ticket is None:
            raise TicketNotFoundError()
        return ticket

    async def save_ticket(self, ticket: Ticket) -> Ticket:
        self._tickets[ticket.id] = ticket
        return ticket

    async def delete_ticket(self, ticket_id: str) -> str:
        if ticket_id not in self._tickets:
            raise TicketNotFoundError()
        del self._tickets[ticket_id]
        return ticket_id

    async def create_user(self, user: User) -> User:
        if user.id in self._users:
            raise UserConflictError()
        self._users[user.id] = user
        return user

    async def update_user(self, user: User) -> User:
        if user.id not in self._users:
            raise UserNotFoundError()
        self._users[user.id] = user
        return user

    async def update_email(self, user_id: str, email: str) -> User:
        user = self._users.get(user_id)
        if user is None:
            raise UserNotFoundError()
        user.email = email.strip()
        return user

    async def user_exists(self, user_id: str) -> bool:
        return user_id in self._users

    def clear(self) -> None:
        self._tickets.clear()
        self._users.clear()