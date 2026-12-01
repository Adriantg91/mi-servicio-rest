class TicketError(Exception):
    """Base class for ticket service errors."""


class TicketNotFoundError(TicketError):
    """Raised when a ticket or user does not exist."""


class TicketConflictError(TicketError):
    """Raised when a ticket operation violates a business rule."""


class UserConflictError(TicketError):
    """Raised when creating a user that already exists."""


class UserNotFoundError(TicketError):
    """Raised when a user does not exist."""


class AuthenticationError(TicketError):
    """Raised when a bearer credential is missing or invalid."""

