"""Unit and integration tests for tournament application services."""

from collections.abc import Callable
from datetime import date

import pytest

from torneos_lucha_api.torneos.exceptions import DomainConflict, NotFoundError
from torneos_lucha_api.torneos.models import Discipline, Role, Tournament, User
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
from torneos_lucha_api.torneos.sqlite_repository import SQLiteTournamentRepository


@pytest.mark.asyncio
async def test_user_service_registers_and_authenticates(
    repository: SQLiteTournamentRepository,
    fixed_today: date,
) -> None:
    service = UserService(repository)
    payload = UserCreate(
        name="Ana",
        email="ANA@example.com",
        password="demo-password",
        belt="azul",
        discipline="jiu_jitsu",
        birth_date="2000-01-01",
        weight_kg=75,
    )

    user = await service.register_user(payload)
    authenticated = await service.login(
        LoginRequest(email="ana@example.com", password="any-demo-password")
    )

    assert user.id == authenticated.id
    assert user.email == "ana@example.com"


@pytest.mark.asyncio
async def test_user_service_rejects_duplicate_email(
    repository: SQLiteTournamentRepository,
) -> None:
    service = UserService(repository)
    payload = UserCreate(
        name="Ana",
        email="ana@example.com",
        password="demo-password",
        belt="azul",
        discipline="judo",
        birth_date="2000-01-01",
        weight_kg=75,
    )
    await service.register_user(payload)

    with pytest.raises(DomainConflict, match="email_already_registered"):
        await service.register_user(payload)


@pytest.mark.asyncio
async def test_user_service_rejects_age_before_fourteenth_birthday(
    repository: SQLiteTournamentRepository,
    fixed_today: date,
) -> None:
    service = UserService(repository)
    payload = UserCreate(
        name="Young fighter",
        email="young@example.com",
        password="demo-password",
        belt="blanco",
        discipline="judo",
        birth_date="2012-12-31",
        weight_kg=66,
    )

    with pytest.raises(
        DomainConflict,
        match="fighter_age_out_of_supported_range",
    ):
        await service.register_user(payload)


@pytest.mark.asyncio
async def test_user_service_rejects_weight_without_category(
    repository: SQLiteTournamentRepository,
) -> None:
    service = UserService(repository)
    payload = UserCreate(
        name="Fighter",
        email="fighter@example.com",
        password="demo-password",
        belt="azul",
        discipline="jiu_jitsu",
        birth_date="2000-01-01",
        weight_kg=98,
    )

    with pytest.raises(DomainConflict, match="weight_out_of_supported_range"):
        await service.register_user(payload)


@pytest.mark.asyncio
async def test_tournament_service_creates_tournament(
    repository: SQLiteTournamentRepository,
) -> None:
    service = TournamentService(repository)
    payload = TournamentCreate(
        name="Open de verano",
        discipline="jiu_jitsu",
        start_date="2026-08-01",
        registration_deadline="2026-07-01",
        price=25,
        currency="EUR",
        age_category="senior",
        weight_category="72_77",
    )

    tournament = await service.create_tournament(payload)

    assert repository.get_tournament(tournament.id) == tournament


@pytest.mark.asyncio
async def test_tournament_service_rejects_deadline_after_start(
    repository: SQLiteTournamentRepository,
) -> None:
    service = TournamentService(repository)
    payload = TournamentCreate(
        name="Open de verano",
        discipline="jiu_jitsu",
        start_date="2026-08-01",
        registration_deadline="2026-08-02",
        price=25,
        currency="EUR",
        age_category="senior",
        weight_category="72_77",
    )

    with pytest.raises(DomainConflict, match="registration_deadline_after_start"):
        await service.create_tournament(payload)


@pytest.mark.asyncio
async def test_tournament_service_hides_closed_tournaments(
    repository: SQLiteTournamentRepository,
    create_tournament: Callable[..., Tournament],
    fixed_today: date,
) -> None:
    open_tournament = create_tournament()
    create_tournament(
        name="Torneo cerrado",
        registration_deadline=date(2026, 6, 14),
    )
    service = TournamentService(repository)

    tournaments = await service.list_available_tournaments()

    assert [item.id for item in tournaments] == [open_tournament.id]


@pytest.mark.asyncio
async def test_registration_service_accepts_eligible_fighter(
    repository: SQLiteTournamentRepository,
    create_user: Callable[..., User],
    create_tournament: Callable[..., Tournament],
    fixed_today: date,
) -> None:
    fighter = create_user()
    tournament = create_tournament()
    service = RegistrationService(repository, repository, repository)

    registration = await service.enroll_fighter(
        tournament.id,
        RegistrationCreate(fighter_id=fighter.id),
    )

    assert registration.fighter_id == fighter.id
    assert repository.get_registration(tournament.id, fighter.id) == registration


@pytest.mark.asyncio
async def test_registration_service_allows_lower_age_category(
    repository: SQLiteTournamentRepository,
    create_user: Callable[..., User],
    create_tournament: Callable[..., Tournament],
    fixed_today: date,
) -> None:
    junior_fighter = create_user(birth_date=date(2010, 1, 1))
    tournament = create_tournament(age_category="senior")
    service = RegistrationService(repository, repository, repository)

    registration = await service.enroll_fighter(
        tournament.id,
        RegistrationCreate(fighter_id=junior_fighter.id),
    )

    assert registration.fighter_id == junior_fighter.id


@pytest.mark.asyncio
async def test_registration_service_rejects_non_fighter(
    repository: SQLiteTournamentRepository,
    create_user: Callable[..., User],
    create_tournament: Callable[..., Tournament],
    fixed_today: date,
) -> None:
    referee = create_user(role=Role.REFEREE)
    tournament = create_tournament()
    service = RegistrationService(repository, repository, repository)

    with pytest.raises(DomainConflict, match="fighter_role_required"):
        await service.enroll_fighter(
            tournament.id,
            RegistrationCreate(fighter_id=referee.id),
        )


@pytest.mark.asyncio
async def test_registration_service_rejects_discipline_mismatch(
    repository: SQLiteTournamentRepository,
    create_user: Callable[..., User],
    create_tournament: Callable[..., Tournament],
    fixed_today: date,
) -> None:
    fighter = create_user(discipline=Discipline.JUDO)
    tournament = create_tournament(discipline=Discipline.JIU_JITSU)
    service = RegistrationService(repository, repository, repository)

    with pytest.raises(DomainConflict, match="discipline_mismatch"):
        await service.enroll_fighter(
            tournament.id,
            RegistrationCreate(fighter_id=fighter.id),
        )


@pytest.mark.asyncio
async def test_registration_service_rejects_closed_registration(
    repository: SQLiteTournamentRepository,
    create_user: Callable[..., User],
    create_tournament: Callable[..., Tournament],
    fixed_today: date,
) -> None:
    fighter = create_user()
    tournament = create_tournament(registration_deadline=date(2026, 6, 14))
    service = RegistrationService(repository, repository, repository)

    with pytest.raises(DomainConflict, match="registration_closed"):
        await service.enroll_fighter(
            tournament.id,
            RegistrationCreate(fighter_id=fighter.id),
        )


@pytest.mark.asyncio
async def test_registration_service_rejects_higher_age_category(
    repository: SQLiteTournamentRepository,
    create_user: Callable[..., User],
    create_tournament: Callable[..., Tournament],
    fixed_today: date,
) -> None:
    older_fighter = create_user(birth_date=date(1990, 1, 1))
    tournament = create_tournament(age_category="senior")
    service = RegistrationService(repository, repository, repository)

    with pytest.raises(
        DomainConflict,
        match="fighter_ineligible_for_age_category",
    ):
        await service.enroll_fighter(
            tournament.id,
            RegistrationCreate(fighter_id=older_fighter.id),
        )


@pytest.mark.asyncio
async def test_registration_service_rejects_higher_weight_category(
    repository: SQLiteTournamentRepository,
    create_user: Callable[..., User],
    create_tournament: Callable[..., Tournament],
    fixed_today: date,
) -> None:
    heavyweight = create_user(weight_kg=101)
    tournament = create_tournament(weight_category="72_77")
    service = RegistrationService(repository, repository, repository)

    with pytest.raises(
        DomainConflict,
        match="fighter_ineligible_for_weight_category",
    ):
        await service.enroll_fighter(
            tournament.id,
            RegistrationCreate(fighter_id=heavyweight.id),
        )


@pytest.mark.asyncio
async def test_registration_service_rejects_duplicate_enrollment(
    repository: SQLiteTournamentRepository,
    create_user: Callable[..., User],
    create_tournament: Callable[..., Tournament],
    fixed_today: date,
) -> None:
    fighter = create_user()
    tournament = create_tournament()
    repository.register(tournament.id, fighter.id)
    service = RegistrationService(repository, repository, repository)

    with pytest.raises(DomainConflict, match="fighter_already_registered"):
        await service.enroll_fighter(
            tournament.id,
            RegistrationCreate(fighter_id=fighter.id),
        )


@pytest.mark.asyncio
async def test_registration_service_maps_missing_entities_to_not_found(
    repository: SQLiteTournamentRepository,
) -> None:
    service = RegistrationService(repository, repository, repository)

    with pytest.raises(NotFoundError, match="tournament_not_found"):
        await service.enroll_fighter(
            "missing",
            RegistrationCreate(fighter_id="missing"),
        )


@pytest.mark.asyncio
async def test_pairing_service_pairs_only_tournament_category(
    repository: SQLiteTournamentRepository,
    create_user: Callable[..., User],
    create_tournament: Callable[..., Tournament],
    fixed_today: date,
) -> None:
    tournament = create_tournament()
    same_category = [create_user(name="A"), create_user(name="B")]
    other_age = [
        create_user(name="C", birth_date=date(1990, 1, 1)),
        create_user(name="D", birth_date=date(1990, 1, 1)),
    ]
    other_weight = [
        create_user(name="E", weight_kg=80),
        create_user(name="F", weight_kg=81),
    ]
    for fighter in same_category + other_age + other_weight:
        repository.register(tournament.id, fighter.id)
    service = MatchService(repository, repository, repository, repository)

    matches = await service.enable_pairings(tournament.id)

    assert len(matches) == 1
    assert {matches[0].fighter_a_id, matches[0].fighter_b_id} == {
        same_category[0].id,
        same_category[1].id,
    }


@pytest.mark.asyncio
async def test_pairing_service_requires_two_fighters_in_target_category(
    repository: SQLiteTournamentRepository,
    create_user: Callable[..., User],
    create_tournament: Callable[..., Tournament],
    fixed_today: date,
) -> None:
    tournament = create_tournament()
    fighter = create_user()
    outside_category = create_user(birth_date=date(1990, 1, 1))
    repository.register(tournament.id, fighter.id)
    repository.register(tournament.id, outside_category.id)
    service = MatchService(repository, repository, repository, repository)

    with pytest.raises(DomainConflict, match="not_enough_fighters"):
        await service.enable_pairings(tournament.id)


@pytest.mark.asyncio
async def test_referee_service_requires_referee_role(
    repository: SQLiteTournamentRepository,
    create_user: Callable[..., User],
    create_tournament: Callable[..., Tournament],
) -> None:
    fighter = create_user()
    tournament = create_tournament()
    service = RefereeService(repository, repository, repository)

    with pytest.raises(DomainConflict, match="referee_role_required"):
        await service.assign_tournament_referee(
            tournament.id,
            RefereeAssignment(referee_id=fighter.id),
        )


@pytest.mark.asyncio
async def test_referee_service_assigns_valid_referee_to_match(
    repository: SQLiteTournamentRepository,
    create_user: Callable[..., User],
    create_tournament: Callable[..., Tournament],
) -> None:
    referee = create_user(role=Role.REFEREE)
    fighters = [create_user(), create_user()]
    tournament = create_tournament()
    match = repository.create_match(
        tournament.id,
        fighters[0].id,
        fighters[1].id,
    )
    service = RefereeService(repository, repository, repository)

    assigned = await service.assign_match_referee(
        match.id,
        RefereeAssignment(referee_id=referee.id),
    )

    assert assigned.referee_id == referee.id
