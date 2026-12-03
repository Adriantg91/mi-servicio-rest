"""HTTP payload contracts."""

from datetime import date
from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from torneos_lucha_api.torneos.models import Belt, Discipline, Role


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class UserCreate(StrictModel):
    name: str = Field(min_length=1, max_length=120)
    email: EmailStr
    password: str = Field(min_length=1, max_length=256)
    role: Role = Role.FIGHTER
    belt: Belt
    discipline: Discipline
    birth_date: date
    weight_kg: float = Field(gt=0)

    @field_validator("role")
    @classmethod
    def reject_public_admin_role(cls, role: Role) -> Role:
        if role is Role.ADMIN:
            raise ValueError("admin_role_cannot_be_self_assigned")
        return role


class LoginRequest(StrictModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=256)


class TournamentCreate(StrictModel):
    name: str = Field(min_length=1, max_length=160)
    discipline: Discipline
    start_date: date
    registration_deadline: date
    price: float = Field(ge=0)
    currency: str = Field(min_length=3, max_length=3, pattern=r"^[A-Z]{3}$")
    age_category: str
    weight_category: str


class RegistrationCreate(StrictModel):
    fighter_id: str = Field(min_length=1)


class RefereeAssignment(StrictModel):
    referee_id: str = Field(min_length=1)

