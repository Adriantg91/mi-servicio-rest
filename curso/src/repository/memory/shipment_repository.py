from uuid import UUID

from src.shipments.models import Shipment
from src.shipments.repository import ShipmentRepository


class InMemoryShipmentRepository(ShipmentRepository):
    def __init__(self) -> None:
        self._shipments: dict[UUID, Shipment] = {}

    async def save(self, shipment: Shipment) -> Shipment:
        if shipment.id is None:
            raise ValueError("Shipment must have an ID before it can be saved")
        self._shipments[shipment.id] = shipment
        return shipment

    async def find_by_id(self, shipment_id: UUID) -> Shipment | None:
        return self._shipments.get(shipment_id)

    async def list_all(self) -> list[Shipment]:
        return list(self._shipments.values())
