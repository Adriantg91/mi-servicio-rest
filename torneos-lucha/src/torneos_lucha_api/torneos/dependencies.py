"""FastAPI dependency wiring for the tournament slice."""

from functools import lru_cache

from torneos_lucha_api.torneos.repository import (
    MatchRepository,
    RegistrationRepository,
    TournamentRepository,
    UserRepository,
)
from torneos_lucha_api.torneos.services.matches import MatchService, RefereeService
from torneos_lucha_api.torneos.services.registrations import RegistrationService
from torneos_lucha_api.torneos.services.tournaments import TournamentService
from torneos_lucha_api.torneos.services.users import UserService
from torneos_lucha_api.torneos.sqlite_repository import SQLiteTournamentRepository


@lru_cache(maxsize=1)
def get_repository() -> SQLiteTournamentRepository:
    """Create and reuse the SQLite adapter."""
    return SQLiteTournamentRepository("torneos.db")


def get_user_service() -> UserService:
    """Provide user use cases with only the user repository contract."""
    repository: UserRepository = get_repository()
    return UserService(repository)


def get_tournament_service() -> TournamentService:
    """Provide tournament use cases with only the tournament contract."""
    repository: TournamentRepository = get_repository()
    return TournamentService(repository)


def get_registration_service() -> RegistrationService:
    """Provide fighter registration with its three required ports."""
    repository = get_repository()
    registrations: RegistrationRepository = repository
    tournaments: TournamentRepository = repository
    users: UserRepository = repository
    return RegistrationService(registrations, tournaments, users)


def get_match_service() -> MatchService:
    """Provide pairing generation with its required repository ports."""
    repository = get_repository()
    matches: MatchRepository = repository
    registrations: RegistrationRepository = repository
    tournaments: TournamentRepository = repository
    users: UserRepository = repository
    return MatchService(matches, registrations, tournaments, users)


def get_referee_service() -> RefereeService:
    """Provide referee assignment with only the required repository ports."""
    repository = get_repository()
    matches: MatchRepository = repository
    tournaments: TournamentRepository = repository
    users: UserRepository = repository
    return RefereeService(matches, tournaments, users)
