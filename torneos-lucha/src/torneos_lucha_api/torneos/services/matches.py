"""Match generation and referee assignment use cases."""

from asyncio import to_thread
from datetime import date

from torneos_lucha_api.torneos.exceptions import DomainConflict, NotFoundError
from torneos_lucha_api.torneos.models import (
    Match,
    age_category_for,
    age_on,
    weight_category_for,
)
from torneos_lucha_api.torneos.repository import (
    MatchRepository,
    RegistrationRepository,
    TournamentRepository,
    UserRepository,
)
from torneos_lucha_api.torneos.schemas import RefereeAssignment


class MatchService:
    """Generate matches using the tournament's registered fighters."""

    def __init__(
        self,
        matches: MatchRepository,
        registrations: RegistrationRepository,
        tournaments: TournamentRepository,
        users: UserRepository,
    ) -> None:
        self.matches = matches
        self.registrations = registrations
        self.tournaments = tournaments
        self.users = users

    async def enable_pairings(self, tournament_id: str) -> list[Match]:
        try:
            tournament = await to_thread(
                self.tournaments.get_tournament,
                tournament_id,
            )
        except LookupError as exc:
            raise NotFoundError(str(exc)) from exc
        registrations = await to_thread(
            self.registrations.list_registrations,
            tournament_id,
        )
        fighters = []
        for registration in registrations:
            fighters.append(
                await to_thread(
                    self.users.get_user,
                    registration.fighter_id,
                )
            )
        eligible = [
            fighter
            for fighter in fighters
            if fighter.discipline == tournament.discipline
            and age_category_for(
                age_on(fighter.birth_date, date.today())
            ).name
            == tournament.age_category
            and weight_category_for(fighter.weight_kg).name
            == tournament.weight_category
        ]
        if len(eligible) < 2:
            raise DomainConflict("not_enough_fighters")

        matches: list[Match] = []
        for index in range(0, len(eligible) - 1, 2):
            matches.append(
                await to_thread(
                    self.matches.create_match,
                    tournament_id,
                    eligible[index].id,
                    eligible[index + 1].id,
                )
            )
        return matches


class RefereeService:
    """Assign referees using only the user, tournament, and match ports."""

    def __init__(
        self,
        matches: MatchRepository,
        tournaments: TournamentRepository,
        users: UserRepository,
    ) -> None:
        self.matches = matches
        self.tournaments = tournaments
        self.users = users

    async def assign_tournament_referee(
        self,
        tournament_id: str,
        payload: RefereeAssignment,
    ) -> dict[str, str]:
        try:
            await to_thread(
                self.tournaments.get_tournament,
                tournament_id,
            )
            referee = await to_thread(
                self.users.get_user,
                payload.referee_id,
            )
        except LookupError as exc:
            raise NotFoundError(str(exc)) from exc
        if referee.role.value != "arbitro":
            raise DomainConflict("referee_role_required")
        return await to_thread(
            self.tournaments.assign_tournament_referee,
            tournament_id,
            referee.id,
        )

    async def assign_match_referee(
        self,
        match_id: str,
        payload: RefereeAssignment,
    ) -> Match:
        try:
            referee = await to_thread(
                self.users.get_user,
                payload.referee_id,
            )
        except LookupError as exc:
            raise NotFoundError(str(exc)) from exc
        if referee.role.value != "arbitro":
            raise DomainConflict("referee_role_required")
        try:
            return await to_thread(
                self.matches.assign_match_referee,
                match_id,
                referee.id,
            )
        except LookupError as exc:
            raise NotFoundError(str(exc)) from exc
