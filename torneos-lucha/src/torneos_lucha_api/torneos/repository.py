"""Narrow repository contracts for tournament use cases."""

from typing import Protocol

from torneos_lucha_api.torneos.models import (
    Belt,
    Discipline,
    Match,
    Registration,
    Role,
    Tournament,
    User,
)


class UserRepository(Protocol):
    """Persistence operations required by user use cases."""

    def create_user(
        self,
        name: str,
        email: str,
        password: str,
        role: Role,
        belt: Belt,
        discipline: Discipline,
        birth_date: str,
        weight_kg: float,
    ) -> User: ...

    def get_user(self, user_id: str) -> User: ...

    def authenticate(self, email: str, password: str) -> User: ...


class TournamentRepository(Protocol):
    """Persistence operations required by tournament use cases."""

    def create_tournament(self, tournament: Tournament) -> Tournament: ...

    def list_tournaments(self) -> list[Tournament]: ...

    def get_tournament(self, tournament_id: str) -> Tournament: ...

    def assign_tournament_referee(
        self,
        tournament_id: str,
        referee_id: str,
    ) -> dict[str, str]: ...


class RegistrationRepository(Protocol):
    """Persistence operations required by registration use cases."""

    def register(
        self,
        tournament_id: str,
        fighter_id: str,
    ) -> Registration: ...

    def get_registration(
        self,
        tournament_id: str,
        fighter_id: str,
    ) -> Registration | None: ...

    def list_registrations(
        self,
        tournament_id: str,
    ) -> list[Registration]: ...


class MatchRepository(Protocol):
    """Persistence operations required by match use cases."""

    def create_match(
        self,
        tournament_id: str,
        fighter_a_id: str,
        fighter_b_id: str,
    ) -> Match: ...

    def assign_match_referee(self, match_id: str, referee_id: str) -> Match: ...
