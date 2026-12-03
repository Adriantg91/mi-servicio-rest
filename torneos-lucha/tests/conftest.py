"""Shared deterministic fixtures for tournament domain tests."""

from collections.abc import Callable
from datetime import date
from pathlib import Path
from uuid import uuid4

import pytest

from torneos_lucha_api.torneos import services
from torneos_lucha_api.torneos.models import (
    Belt,
    Discipline,
    Role,
    Tournament,
    User,
)
from torneos_lucha_api.torneos.sqlite_repository import SQLiteTournamentRepository


@pytest.fixture
def repository(tmp_path: Path) -> SQLiteTournamentRepository:
    """Create an isolated SQLite adapter for one test."""
    return SQLiteTournamentRepository(str(tmp_path / "test.sqlite"))


@pytest.fixture
def fixed_today(monkeypatch: pytest.MonkeyPatch) -> date:
    """Freeze the application clock for service-rule tests."""

    class FrozenDate(date):
        @classmethod
        def today(cls) -> date:
            return cls(2026, 6, 15)

    for module in (
        services.users,
        services.tournaments,
        services.registrations,
        services.matches,
    ):
        monkeypatch.setattr(module, "date", FrozenDate)
    return FrozenDate.today()


@pytest.fixture
def create_user(
    repository: SQLiteTournamentRepository,
) -> Callable[..., User]:
    """Create users directly through the real repository adapter."""

    def factory(
        *,
        name: str = "Fighter",
        email: str | None = None,
        role: Role = Role.FIGHTER,
        discipline: Discipline = Discipline.JIU_JITSU,
        birth_date: date = date(2000, 1, 1),
        weight_kg: float = 75,
    ) -> User:
        return repository.create_user(
            name=name,
            email=email or f"{uuid4()}@example.com",
            password="discarded",
            role=role,
            belt=Belt.BLUE,
            discipline=discipline,
            birth_date=birth_date.isoformat(),
            weight_kg=weight_kg,
        )

    return factory


@pytest.fixture
def create_tournament(
    repository: SQLiteTournamentRepository,
) -> Callable[..., Tournament]:
    """Create a tournament directly through the real repository adapter."""

    def factory(
        *,
        name: str = "Open de verano",
        discipline: Discipline = Discipline.JIU_JITSU,
        start_date: date = date(2026, 8, 1),
        registration_deadline: date = date(2026, 7, 1),
        age_category: str = "senior",
        weight_category: str = "72_77",
    ) -> Tournament:
        tournament = Tournament(
            id=str(uuid4()),
            name=name,
            discipline=discipline,
            start_date=start_date,
            registration_deadline=registration_deadline,
            price=25,
            currency="EUR",
            age_category=age_category,
            weight_category=weight_category,
        )
        return repository.create_tournament(tournament)

    return factory
