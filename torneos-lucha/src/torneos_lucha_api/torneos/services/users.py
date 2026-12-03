"""User registration and login use cases."""

import sqlite3
from asyncio import to_thread
from datetime import date

from torneos_lucha_api.torneos.exceptions import DomainConflict
from torneos_lucha_api.torneos.models import (
    User,
    age_on,
    age_category_for,
    weight_category_for,
)
from torneos_lucha_api.torneos.repository import UserRepository
from torneos_lucha_api.torneos.schemas import LoginRequest, UserCreate


class UserService:
    """Apply user business rules using only the user repository contract."""

    def __init__(self, repository: UserRepository) -> None:
        self.repository = repository

    async def register_user(self, payload: UserCreate) -> User:
        age = age_on(payload.birth_date, date.today())
        if age < 14 or age > 80:
            raise DomainConflict("fighter_age_out_of_supported_range")
        try:
            age_category_for(age)
            weight_category_for(payload.weight_kg)
        except ValueError as exc:
            raise DomainConflict(str(exc)) from exc
        try:
            return await to_thread(
                self.repository.create_user,
                name=payload.name,
                email=payload.email.lower(),
                password=payload.password,
                role=payload.role,
                belt=payload.belt,
                discipline=payload.discipline,
                birth_date=payload.birth_date.isoformat(),
                weight_kg=payload.weight_kg,
            )
        except sqlite3.IntegrityError as exc:
            raise DomainConflict("email_already_registered") from exc

    async def login(self, payload: LoginRequest) -> User:
        try:
            return await to_thread(
                self.repository.authenticate,
                payload.email.lower(),
                payload.password,
            )
        except LookupError as exc:
            raise DomainConflict("invalid_credentials") from exc
