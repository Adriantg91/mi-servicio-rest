"""HTTP routes for tournament use cases."""

from fastapi import APIRouter, Depends

from torneos_lucha_api.torneos.dependencies import (
    get_match_service,
    get_referee_service,
    get_registration_service,
    get_tournament_service,
    get_user_service,
)
from torneos_lucha_api.torneos.schemas import (
    LoginRequest,
    RefereeAssignment,
    RegistrationCreate,
    TournamentCreate,
    UserCreate,
)
from torneos_lucha_api.torneos.services.matches import MatchService, RefereeService
from torneos_lucha_api.torneos.services.registrations import RegistrationService
from torneos_lucha_api.torneos.services.tournaments import TournamentService
from torneos_lucha_api.torneos.services.users import UserService

router = APIRouter(prefix="/v1", tags=["torneos"])


@router.post("/users", status_code=201)
async def register_user(
    payload: UserCreate,
    service: UserService = Depends(get_user_service),
) -> dict[str, object]:
    """Register a public fighter or referee profile."""
    user = await service.register_user(payload)
    return {
        "id": user.id,
        "name": user.name,
        "email": user.email,
        "role": user.role.value,
        "belt": user.belt.value,
        "discipline": user.discipline.value,
        "birth_date": user.birth_date.isoformat(),
        "weight_kg": user.weight_kg,
    }


@router.post("/sessions")
async def login(
    payload: LoginRequest,
    service: UserService = Depends(get_user_service),
) -> dict[str, str]:
    """Authenticate a user using the local identity store."""
    user = await service.login(payload)
    return {"user_id": user.id, "status": "authenticated"}


@router.get("/tournaments")
async def list_available_tournaments(
    service: TournamentService = Depends(get_tournament_service),
) -> list[dict[str, object]]:
    """List tournaments accepting registrations."""
    tournaments = await service.list_available_tournaments()
    return [
        {
            "id": item.id,
            "name": item.name,
            "discipline": item.discipline.value,
            "start_date": item.start_date.isoformat(),
            "registration_deadline": item.registration_deadline.isoformat(),
            "price": item.price,
            "currency": item.currency,
            "age_category": item.age_category,
            "weight_category": item.weight_category,
        }
        for item in tournaments
    ]


@router.post("/tournaments/{tournament_id}/registrations", status_code=201)
async def enroll_fighter(
    tournament_id: str,
    payload: RegistrationCreate,
    service: RegistrationService = Depends(get_registration_service),
) -> dict[str, str]:
    """Register an eligible fighter in a tournament."""
    registration = await service.enroll_fighter(tournament_id, payload)
    return {
        "id": registration.id,
        "tournament_id": registration.tournament_id,
        "fighter_id": registration.fighter_id,
    }


@router.post("/admin/tournaments", status_code=201)
async def create_tournament(
    payload: TournamentCreate,
    service: TournamentService = Depends(get_tournament_service),
) -> dict[str, object]:
    """Create a tournament."""
    tournament = await service.create_tournament(payload)
    return {
        "id": tournament.id,
        "name": tournament.name,
        "discipline": tournament.discipline.value,
        "start_date": tournament.start_date.isoformat(),
        "registration_deadline": tournament.registration_deadline.isoformat(),
        "price": tournament.price,
        "currency": tournament.currency,
        "age_category": tournament.age_category,
        "weight_category": tournament.weight_category,
    }


@router.post(
    "/admin/tournaments/{tournament_id}/referees",
    status_code=201,
)
async def assign_tournament_referee(
    tournament_id: str,
    payload: RefereeAssignment,
    service: RefereeService = Depends(get_referee_service),
) -> dict[str, str]:
    """Assign an eligible referee to a tournament."""
    assignment = await service.assign_tournament_referee(
        tournament_id,
        payload,
    )
    return assignment


@router.post(
    "/admin/tournaments/{tournament_id}/pairings/enable",
    status_code=201,
)
async def enable_pairings(
    tournament_id: str,
    service: MatchService = Depends(get_match_service),
) -> list[dict[str, str | None]]:
    """Create pairings for eligible registered fighters."""
    matches = await service.enable_pairings(tournament_id)
    return [
        {
            "id": match.id,
            "tournament_id": match.tournament_id,
            "fighter_a_id": match.fighter_a_id,
            "fighter_b_id": match.fighter_b_id,
            "referee_id": match.referee_id,
        }
        for match in matches
    ]


@router.post("/admin/matches/{match_id}/referee", status_code=200)
async def assign_match_referee(
    match_id: str,
    payload: RefereeAssignment,
    service: RefereeService = Depends(get_referee_service),
) -> dict[str, str | None]:
    """Assign a referee to an existing match."""
    match = await service.assign_match_referee(match_id, payload)
    return {
        "id": match.id,
        "tournament_id": match.tournament_id,
        "fighter_a_id": match.fighter_a_id,
        "fighter_b_id": match.fighter_b_id,
        "referee_id": match.referee_id,
    }
