from abc import ABC, abstractmethod

from tickets.models import Ticket, User


class TicketRepository(ABC):
    @abstractmethod
    async def list_tickets(self) -> list[Ticket]:
        ...

    @abstractmethod
    async def get_ticket(self, ticket_id: str) -> Ticket:
        ...

    @abstractmethod
    async def create_ticket(self, ticket: Ticket) -> Ticket:
        ...

    @abstractmethod
    async def save_ticket(self, ticket: Ticket) -> Ticket:
        ...

    @abstractmethod
    async def delete_ticket(self, ticket_id: str) -> str:
        ...

class UserReader(ABC):
    @abstractmethod
    async def user_exists(self, user_id: str) -> bool:
        ...


class UserWriter(ABC):
    @abstractmethod
    async def create_user(self, user: User) -> User:
        ...

    @abstractmethod
    async def update_user(self, user: User) -> User:
        ...

    @abstractmethod
    async def update_email(self, user_id: str, email: str) -> User:
        ...
