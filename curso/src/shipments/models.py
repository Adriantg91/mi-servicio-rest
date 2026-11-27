from dataclasses import dataclass
from enum import Enum
from uuid import UUID, uuid4

from src.shipments.exceptions import InvalidShipment


class ShipmentStatus(str, Enum):
    CREATED = "created"
    CANCELLED = "cancelled"


@dataclass(slots=True)
class Shipment:
    recipient_name: str
    destination_address: str
    package_description: str
    id: UUID | None = None
    status: ShipmentStatus = ShipmentStatus.CREATED

    def __post_init__(self) -> None:
        if not self.recipient_name.strip():
            raise InvalidShipment("recipient_name must not be empty")
        if not self.destination_address.strip():
            raise InvalidShipment("destination_address must not be empty")
        if not self.package_description.strip():
            raise InvalidShipment("package_description must not be empty")
        if self.id is None:
            self.id = uuid4()

    def cancel(self) -> None:
        from src.shipments.exceptions import ShipmentAlreadyCancelled

        if self.status == ShipmentStatus.CANCELLED:
            raise ShipmentAlreadyCancelled("Shipment is already cancelled")
        self.status = ShipmentStatus.CANCELLED
