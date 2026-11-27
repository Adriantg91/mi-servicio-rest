from fastapi import Depends

from src.repository.memory.shipment_repository import InMemoryShipmentRepository
from src.shipments.repository import ShipmentRepository
from src.shipments.service import (
    CancelShipmentService,
    CreateShipmentService,
    ListShipmentsService,
)


_repository = InMemoryShipmentRepository()


def get_shipment_repository() -> ShipmentRepository:
    return _repository


def get_create_shipment_service(
    repository: ShipmentRepository = Depends(get_shipment_repository),
) -> CreateShipmentService:
    return CreateShipmentService(repository)


def get_list_shipments_service(
    repository: ShipmentRepository = Depends(get_shipment_repository),
) -> ListShipmentsService:
    return ListShipmentsService(repository)


def get_cancel_shipment_service(
    repository: ShipmentRepository = Depends(get_shipment_repository),
) -> CancelShipmentService:
    return CancelShipmentService(repository)
