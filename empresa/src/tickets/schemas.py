import re
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator

from tickets.models import TicketStatus


EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class ApiModel(BaseModel):
    model_config = ConfigDict(extra="forbid", from_attributes=True)


class TicketCreate(ApiModel):
    title: str = Field(min_length=1, max_length=200)
    description: str = Field(min_length=1, max_length=4000)
    requester_id: str = Field(min_length=1, max_length=100)


class TicketAssign(ApiModel):
    technician_id: str = Field(min_length=1, max_length=100)
    response: str = Field(min_length=1, max_length=4000)


class TicketStatusUpdate(ApiModel):
    status: TicketStatus
    response: Optional[str] = Field(default=None, max_length=4000)


class UserCreate(ApiModel):
    name: str = Field(min_length=1, max_length=200)
    email: str = Field(min_length=3, max_length=320)

    @field_validator("email")
    @classmethod
    def validate_email(cls, value: str) -> str:
        if not EMAIL_PATTERN.fullmatch(value):
            raise ValueError("invalid email")
        return value


class EmailUpdate(ApiModel):
    email: str = Field(min_length=3, max_length=320)

    @field_validator("email")
    @classmethod
    def validate_email(cls, value: str) -> str:
        if not EMAIL_PATTERN.fullmatch(value):
            raise ValueError("invalid email")
        return value


class TicketResponse(ApiModel):
    id: str
    title: str
    description: str
    requester_id: str
    status: TicketStatus
    technician_id: Optional[str] = None
    response: Optional[str] = None


class TicketListResponse(ApiModel):
    tickets: list[TicketResponse]


class TicketDeletedResponse(ApiModel):
    id: str


class UserResponse(ApiModel):
    id: str
    name: str
    email: str


class HealthResponse(ApiModel):
    status: str


class UserUpdate(UserCreate):
    pass

