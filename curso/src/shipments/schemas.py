from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from src.shipments.models import ShipmentStatus


class ShipmentCreate(BaseModel):
    recipient_name: str = Field(min_length=1)
    destination_address: str = Field(min_length=1)
    package_description: str = Field(min_length=1)


class ShipmentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    recipient_name: str
    destination_address: str
    package_description: str
    status: ShipmentStatus
