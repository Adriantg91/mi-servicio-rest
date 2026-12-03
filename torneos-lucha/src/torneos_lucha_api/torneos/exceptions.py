"""Domain-slice exceptions."""


class UseCaseNotImplemented(RuntimeError):
    """Raised when a scaffold-only use case is invoked."""

    def __init__(self, use_case: str) -> None:
        self.use_case = use_case
        super().__init__(use_case)


class DomainConflict(RuntimeError):
    """Raised when a valid operation violates tournament business rules."""


class NotFoundError(RuntimeError):
    """Raised when a requested entity does not exist."""
