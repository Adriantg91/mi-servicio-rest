class ShipmentDomainError(Exception):
    """Base exception for shipment domain rules."""


class InvalidShipment(ShipmentDomainError):
    """Raised when shipment data violates a domain invariant."""


class ShipmentNotFound(ShipmentDomainError):
    """Raised when a shipment cannot be found."""


class ShipmentAlreadyCancelled(ShipmentDomainError):
    """Raised when a shipment is already cancelled."""
