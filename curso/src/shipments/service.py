from uuid import UUID

from src.shipments.exceptions import ShipmentNotFound
from src.shipments.models import Shipment
from src.shipments.repository import ShipmentRepository


class CreateShipmentService:
    def __init__(self, repository: ShipmentRepository) -> None:
        self._repository = repository

    async def execute(
        self,
        recipient_name: str,
        destination_address: str,
        package_description: str,
    ) -> Shipment:
        shipment = Shipment(
            recipient_name=recipient_name,
            destination_address=destination_address,
            package_description=package_description,
        )
        return await self._repository.save(shipment)


class ListShipmentsService:
    def __init__(self, repository: ShipmentRepository) -> None:
        self._repository = repository

    async def execute(self) -> list[Shipment]:
        return await self._repository.list_all()


class CancelShipmentService:
    def __init__(self, repository: ShipmentRepository) -> None:
        self._repository = repository

    async def execute(self, shipment_id: UUID) -> Shipment:
        shipment = await self._repository.find_by_id(shipment_id)
        if shipment is None:
            raise ShipmentNotFound("Shipment not found")

        shipment.cancel()
        return await self._repository.save(shipment)
