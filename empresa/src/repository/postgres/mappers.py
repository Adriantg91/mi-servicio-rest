from repository.postgres.orm_models import TicketRecord, UserRecord
from tickets.models import Ticket, TicketStatus, User


def ticket_to_record(ticket: Ticket) -> TicketRecord:
    """Convert a ticket domain entity to a PostgreSQL record."""
    return TicketRecord(
        id=ticket.id,
        title=ticket.title,
        description=ticket.description,
        requester_id=ticket.requester_id,
        status=ticket.status.value,
        technician_id=ticket.technician_id,
        response=ticket.response,
    )


def ticket_to_domain(record: TicketRecord) -> Ticket:
    """Convert a PostgreSQL record to a ticket domain entity."""
    return Ticket(
        ticket_id=record.id,
        title=record.title,
        description=record.description,
        requester_id=record.requester_id,
        status=TicketStatus(record.status),
        technician_id=record.technician_id,
        response=record.response,
    )


def user_to_record(user: User) -> UserRecord:
    """Convert a user domain entity to a PostgreSQL record."""
    return UserRecord(id=user.id, name=user.name, email=user.email)


def user_to_domain(record: UserRecord) -> User:
    """Convert a PostgreSQL record to a user domain entity."""
    return User(user_id=record.id, name=record.name, email=record.email)
