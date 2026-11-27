import pytest

from src.repository.memory.shipment_repository import InMemoryShipmentRepository
from src.shipments.service import CreateShipmentService


@pytest.mark.asyncio
async def test_create_shipment() -> None:
    repository = InMemoryShipmentRepository()
    service = CreateShipmentService(repository)

    shipment = await service.execute(
        recipient_name="Ana Perez",
        destination_address="Madrid",
        package_description="Box",
    )

    assert shipment.recipient_name == "Ana Perez"
    assert shipment.status.value == "created"
