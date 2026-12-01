from enum import Enum
from typing import Optional

from tickets.errors import TicketConflictError


class TicketStatus(str, Enum):
    OPEN = "open"
    IN_PROGRESS = "in_progress"
    RESOLVED = "resolved"
    CLOSED = "closed"


class Ticket:
    def __init__(
        self,
        ticket_id: str,
        title: str,
        description: str,
        requester_id: str,
        status: TicketStatus = TicketStatus.OPEN,
        technician_id: Optional[str] = None,
        response: Optional[str] = None,
    ) -> None:
        self.id = ticket_id
        self.title = title
        self.description = description
        self.requester_id = requester_id
        self.status = status
        self.technician_id = technician_id
        self.response = response

    def assign(self, technician_id: str, response: str) -> None:
        if self.status is not TicketStatus.OPEN:
            raise TicketConflictError()
        if not response.strip():
            raise TicketConflictError()
        self.technician_id = technician_id
        self.response = response.strip()
        self.status = TicketStatus.IN_PROGRESS

    def change_status(
        self,
        status: TicketStatus,
        response: str | None = None,
    ) -> None:
        if response is not None:
            if not response.strip():
                raise TicketConflictError()
            self.response = response.strip()
        if status in (TicketStatus.OPEN, TicketStatus.IN_PROGRESS):
            if not self.response or not self.response.strip():
                raise TicketConflictError()
        self.status = status


class User:
    def __init__(self, user_id: str, name: str, email: str) -> None:
        self.id = user_id
        self.name = name
        self.email = email


