from repository.postgres.orm_models import TicketRecord, UserRecord
from repository.postgres.ticket_repository import PostgresTicketRepository
from tickets.models import TicketStatus


def test_ticket_record_maps_to_domain() -> None:
    record = TicketRecord(
        id="ticket-1",
        title="Printer",
        description="Offline",
        requester_id="user-1",
        status="open",
        technician_id=None,
        response=None,
    )

    ticket = PostgresTicketRepository._ticket_to_domain(record)

    assert ticket.id == "ticket-1"
    assert ticket.status is TicketStatus.OPEN
    assert ticket.technician_id is None


def test_user_record_maps_to_domain() -> None:
    record = UserRecord(id="user-1", name="Ada", email="ada@example.com")

    user = PostgresTicketRepository._user_to_domain(record)

    assert user.id == "user-1"
    assert user.name == "Ada"
    assert user.email == "ada@example.com"