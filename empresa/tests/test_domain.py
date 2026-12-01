import pytest

from tickets.errors import TicketConflictError
from tickets.models import Ticket, TicketStatus


def test_assign_moves_open_ticket_to_in_progress() -> None:
    ticket = Ticket("ticket-1", "Printer", "Offline", "user-1")

    ticket.assign("tech-1", "  Investigating  ")

    assert ticket.status is TicketStatus.IN_PROGRESS
    assert ticket.technician_id == "tech-1"
    assert ticket.response == "Investigating"


def test_assign_rejects_non_open_ticket() -> None:
    ticket = Ticket(
        "ticket-1",
        "Printer",
        "Offline",
        "user-1",
        status=TicketStatus.CLOSED,
    )

    with pytest.raises(TicketConflictError):
        ticket.assign("tech-1", "Investigating")


def test_open_status_requires_response() -> None:
    ticket = Ticket("ticket-1", "Printer", "Offline", "user-1")

    with pytest.raises(TicketConflictError):
        ticket.change_status(TicketStatus.OPEN)