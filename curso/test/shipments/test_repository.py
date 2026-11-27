import pytest

from src.repository.memory.shipment_repository import InMemoryShipmentRepository
from src.shipments.models import Shipment


@pytest.mark.asyncio
async def test_memory_repository_saves_shipment() -> None:
    repository = InMemoryShipmentRepository()
    shipment = Shipment("Ana Perez", "Madrid", "Box")

    saved = await repository.save(shipment)

    assert saved.id == shipment.id
