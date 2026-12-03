"""Fighter registration use cases."""

from asyncio import to_thread
from datetime import date

from torneos_lucha_api.torneos.exceptions import DomainConflict, NotFoundError
from torneos_lucha_api.torneos.models import (
    AGE_CATEGORIES,
    WEIGHT_CATEGORIES,
    Registration,
    age_on,
    age_category_for,
    weight_category_for,
)
from torneos_lucha_api.torneos.repository import (
    RegistrationRepository,
    TournamentRepository,
    UserRepository,
)
from torneos_lucha_api.torneos.schemas import RegistrationCreate


class RegistrationService:
    """Enforce eligibility rules using only required repository contracts."""

    def __init__(
        self,
        registrations: RegistrationRepository,
        tournaments: TournamentRepository,
        users: UserRepository,
    ) -> None:
        self.registrations = registrations
        self.tournaments = tournaments
        self.users = users

    async def enroll_fighter(
        self,
        tournament_id: str,
        payload: RegistrationCreate,
    ) -> Registration:
        try:
            tournament = await to_thread(
                self.tournaments.get_tournament,
                tournament_id,
            )
            fighter = await to_thread(
                self.users.get_user,
                payload.fighter_id,
            )
        except LookupError as exc:
            raise NotFoundError(str(exc)) from exc
        if fighter.role.value != "luchador":
            raise DomainConflict("fighter_role_required")
        if fighter.discipline != tournament.discipline:
            raise DomainConflict("discipline_mismatch")
        if date.today() > tournament.registration_deadline:
            raise DomainConflict("registration_closed")
        age = age_on(fighter.birth_date, date.today())
        fighter_age = age_category_for(age)
        fighter_weight = weight_category_for(fighter.weight_kg)
        age_categories = [category.name for category in AGE_CATEGORIES]
        weight_categories = [category.name for category in WEIGHT_CATEGORIES]
        if age_categories.index(fighter_age.name) > age_categories.index(
            tournament.age_category
        ):
            raise DomainConflict("fighter_ineligible_for_age_category")
        if weight_categories.index(fighter_weight.name) > weight_categories.index(
            tournament.weight_category
        ):
            raise DomainConflict("fighter_ineligible_for_weight_category")
        registration = await to_thread(
            self.registrations.get_registration,
            tournament_id,
            fighter.id,
        )
        if registration:
            raise DomainConflict("fighter_already_registered")
        return await to_thread(
            self.registrations.register,
            tournament_id,
            fighter.id,
        )
