from fastapi import APIRouter, Depends, HTTPException, status

from uuid import UUID

from src.shipments.dependencies import (
    get_cancel_shipment_service,
    get_create_shipment_service,
    get_list_shipments_service,
)
from src.shipments.exceptions import (
    InvalidShipment,
    ShipmentAlreadyCancelled,
    ShipmentNotFound,
)
from src.shipments.schemas import ShipmentCreate, ShipmentResponse
from src.shipments.service import (
    CancelShipmentService,
    CreateShipmentService,
    ListShipmentsService,
)

router = APIRouter(prefix="/v1/shipments", tags=["shipments"])


@router.post("", response_model=ShipmentResponse, status_code=status.HTTP_201_CREATED)
async def create_shipment(
    payload: ShipmentCreate,
    service: CreateShipmentService = Depends(get_create_shipment_service),
) -> ShipmentResponse:
    try:
        shipment = await service.execute(
            recipient_name=payload.recipient_name,
            destination_address=payload.destination_address,
            package_description=payload.package_description,
        )
    except InvalidShipment as error:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(error)) from error

    return ShipmentResponse.model_validate(shipment)


@router.get("", response_model=list[ShipmentResponse])
async def list_shipments(
    service: ListShipmentsService = Depends(get_list_shipments_service),
) -> list[ShipmentResponse]:
    shipments = await service.execute()
    return [ShipmentResponse.model_validate(shipment) for shipment in shipments]


@router.patch("/{shipment_id}/cancel", response_model=ShipmentResponse)
async def cancel_shipment(
    shipment_id: UUID,
    service: CancelShipmentService = Depends(get_cancel_shipment_service),
) -> ShipmentResponse:
    try:
        shipment = await service.execute(shipment_id)
    except ShipmentNotFound as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error)) from error
    except ShipmentAlreadyCancelled as error:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(error)) from error

    return ShipmentResponse.model_validate(shipment)
