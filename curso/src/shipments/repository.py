from abc import ABC, abstractmethod
from uuid import UUID

from src.shipments.models import Shipment


class ShipmentRepository(ABC):
    @abstractmethod
    async def save(self, shipment: Shipment) -> Shipment:
        """Persist a shipment and return it."""

    @abstractmethod
    async def find_by_id(self, shipment_id: UUID) -> Shipment | None:
        """Find a shipment by ID."""

    @abstractmethod
    async def list_all(self) -> list[Shipment]:
        """List all shipments."""
