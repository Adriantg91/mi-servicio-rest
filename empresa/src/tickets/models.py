from dataclasses import dataclass
from enum import Enum

from tickets.errors import TicketConflictError


class TicketStatus(str, Enum):
    OPEN = "open"
    IN_PROGRESS = "in_progress"
    RESOLVED = "resolved"
    CLOSED = "closed"


_ALLOWED_STATUS_TRANSITIONS = {
    TicketStatus.OPEN: {
        TicketStatus.OPEN,
        TicketStatus.IN_PROGRESS,
        TicketStatus.RESOLVED,
        TicketStatus.CLOSED,
    },
    TicketStatus.IN_PROGRESS: {
        TicketStatus.IN_PROGRESS,
        TicketStatus.RESOLVED,
        TicketStatus.CLOSED,
    },
    TicketStatus.RESOLVED: {
        TicketStatus.RESOLVED,
        TicketStatus.CLOSED,
    },
    TicketStatus.CLOSED: {TicketStatus.CLOSED},
}


@dataclass(slots=True)
class Ticket:
    ticket_id: str
    title: str
    description: str
    requester_id: str
    status: TicketStatus = TicketStatus.OPEN
    technician_id: str | None = None
    response: str | None = None

    @property
    def id(self) -> str:
        return self.ticket_id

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
        if status not in _ALLOWED_STATUS_TRANSITIONS[self.status]:
            raise TicketConflictError()
        if response is not None:
            if not response.strip():
                raise TicketConflictError()
            self.response = response.strip()
        if status in (TicketStatus.OPEN, TicketStatus.IN_PROGRESS):
            if not self.response or not self.response.strip():
                raise TicketConflictError()
        self.status = status


@dataclass(slots=True)
class User:
    user_id: str
    name: str
    email: str

    @property
    def id(self) -> str:
        return self.user_id


