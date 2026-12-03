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


@pytest.mark.parametrize("response", ["", "   ", "\t"])
def test_assign_rejects_empty_response(response: str) -> None:
    ticket = Ticket("ticket-1", "Printer", "Offline", "user-1")

    with pytest.raises(TicketConflictError):
        ticket.assign("tech-1", response)


@pytest.mark.parametrize("status", [TicketStatus.OPEN, TicketStatus.IN_PROGRESS])
def test_active_status_requires_response(status: TicketStatus) -> None:
    ticket = Ticket("ticket-1", "Printer", "Offline", "user-1")

    with pytest.raises(TicketConflictError):
        ticket.change_status(status)


@pytest.mark.parametrize("status", [TicketStatus.RESOLVED, TicketStatus.CLOSED])
def test_terminal_status_does_not_require_response(status: TicketStatus) -> None:
    ticket = Ticket("ticket-1", "Printer", "Offline", "user-1")

    ticket.change_status(status)

    assert ticket.status is status


def test_change_status_trims_response() -> None:
    ticket = Ticket("ticket-1", "Printer", "Offline", "user-1")

    ticket.change_status(TicketStatus.RESOLVED, "  Fixed  ")

    assert ticket.status is TicketStatus.RESOLVED
    assert ticket.response == "Fixed"


def test_change_status_rejects_empty_response() -> None:
    ticket = Ticket("ticket-1", "Printer", "Offline", "user-1")

    with pytest.raises(TicketConflictError):
        ticket.change_status(TicketStatus.RESOLVED, "   ")


@pytest.mark.parametrize(
    ("current_status", "next_status"),
    [
        (TicketStatus.IN_PROGRESS, TicketStatus.OPEN),
        (TicketStatus.RESOLVED, TicketStatus.OPEN),
        (TicketStatus.RESOLVED, TicketStatus.IN_PROGRESS),
        (TicketStatus.CLOSED, TicketStatus.OPEN),
        (TicketStatus.CLOSED, TicketStatus.IN_PROGRESS),
        (TicketStatus.CLOSED, TicketStatus.RESOLVED),
    ],
)
def test_ticket_cannot_return_to_a_previous_status(
    current_status: TicketStatus,
    next_status: TicketStatus,
) -> None:
    ticket = Ticket(
        "ticket-1",
        "Printer",
        "Offline",
        "user-1",
        status=current_status,
        response="Investigating",
    )

    with pytest.raises(TicketConflictError):
        ticket.change_status(next_status)


def test_ticket_id_property_returns_ticket_id() -> None:
    ticket = Ticket("ticket-1", "Printer", "Offline", "user-1")

    assert ticket.id == "ticket-1"
