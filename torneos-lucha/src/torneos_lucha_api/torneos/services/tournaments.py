"""Tournament creation and listing use cases."""

from asyncio import to_thread
from datetime import date
from uuid import uuid4

from torneos_lucha_api.torneos.exceptions import DomainConflict
from torneos_lucha_api.torneos.models import (
    AGE_CATEGORIES,
    WEIGHT_CATEGORIES,
    Tournament,
)
from torneos_lucha_api.torneos.repository import TournamentRepository
from torneos_lucha_api.torneos.schemas import TournamentCreate


class TournamentService:
    """Manage tournament lifecycle using only its repository contract."""

    def __init__(self, repository: TournamentRepository) -> None:
        self.repository = repository

    async def list_available_tournaments(self) -> list[Tournament]:
        """List tournaments whose registration deadline has not passed."""
        today = date.today()
        tournaments = await to_thread(
            self.repository.list_tournaments
        )
        return [
            tournament
            for tournament in tournaments
            if tournament.registration_deadline >= today
        ]

    async def create_tournament(
        self,
        payload: TournamentCreate,
    ) -> Tournament:
        if payload.registration_deadline > payload.start_date:
            raise DomainConflict("registration_deadline_after_start")
        if payload.age_category not in {
            category.name for category in AGE_CATEGORIES
        }:
            raise DomainConflict("invalid_age_category")
        if payload.weight_category not in {
            category.name for category in WEIGHT_CATEGORIES
        }:
            raise DomainConflict("invalid_weight_category")
        tournament = Tournament(
            id=str(uuid4()),
            name=payload.name,
            discipline=payload.discipline,
            start_date=payload.start_date,
            registration_deadline=payload.registration_deadline,
            price=payload.price,
            currency=payload.currency,
            age_category=payload.age_category,
            weight_category=payload.weight_category,
        )
        return await to_thread(
            self.repository.create_tournament,
            tournament,
        )
