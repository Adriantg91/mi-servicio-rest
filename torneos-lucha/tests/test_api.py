"""HTTP contract tests for the scaffold."""

from collections.abc import Iterator
from threading import current_thread, main_thread

import pytest
from httpx import ASGITransport, AsyncClient
from pathlib import Path

from torneos_lucha_api.main import app
from torneos_lucha_api.torneos.dependencies import (
    get_repository,
    get_tournament_service,
)


@pytest.fixture(autouse=True)
def isolate_database(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> Iterator[None]:
    monkeypatch.chdir(tmp_path)
    get_repository.cache_clear()
    yield
    get_repository.cache_clear()


@pytest.mark.asyncio
async def test_health_endpoint_reports_api_status() -> None:
    """The health endpoint reports process readiness."""
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        response = await client.get("/status/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


@pytest.mark.asyncio
async def test_homepage_serves_the_tournament_interface() -> None:
    """The root route serves the Spanish tournament web interface."""
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        response = await client.get("/")

    assert response.status_code == 200
    assert "Tu próximo" in response.text
    assert "/static/app.js" in response.text


@pytest.mark.asyncio
async def test_frontend_assets_are_served() -> None:
    """The JavaScript application is available from the static route."""
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        response = await client.get("/static/app.js")

    assert response.status_code == 200
    assert "loadTournaments" in response.text


@pytest.mark.asyncio
async def test_registration_accepts_a_valid_user() -> None:
    """A complete fighter payload creates a persistent user."""
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        response = await client.post(
            "/v1/users",
            json={
                "name": "Ana",
                "email": "ana@example.com",
                "password": "not-stored",
                "role": "luchador",
                "belt": "azul",
                "discipline": "jiu_jitsu",
                "birth_date": "2000-01-01",
                "weight_kg": 75,
            },
        )

    assert response.status_code == 201
    assert response.json()["email"] == "ana@example.com"


@pytest.mark.asyncio
async def test_public_registration_rejects_admin_role() -> None:
    """A public account request cannot assign the administrator role."""
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        response = await client.post(
            "/v1/users",
            json={
                "name": "Admin",
                "email": "admin@example.com",
                "password": "demo-password",
                "role": "admin",
                "belt": "negro",
                "discipline": "jiu_jitsu",
                "birth_date": "1990-01-01",
                "weight_kg": 75,
            },
        )

    assert response.status_code == 422


@pytest.mark.asyncio
async def test_admin_operation_rejects_missing_tournament() -> None:
    """Pairing operations return a not-found envelope for unknown input."""
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        response = await client.post(
            "/v1/admin/tournaments/tournament-1/pairings/enable"
        )

    assert response.status_code == 404
    assert response.json() == {"detail": "tournament_not_found"}


@pytest.mark.asyncio
async def test_registration_rejects_unsupported_age() -> None:
    """The domain rejects ages outside the supported 14–80 range."""
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        response = await client.post(
            "/v1/users",
            json={
                "name": "Adult",
                "email": "adult@example.com",
                "password": "not-stored",
                "role": "luchador",
                "belt": "negro",
                "discipline": "judo",
                "birth_date": "2015-01-01",
                "weight_kg": 75,
            },
        )

    assert response.status_code == 409


@pytest.mark.asyncio
async def test_sqlite_call_runs_outside_the_event_loop(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Synchronous SQLite operations are dispatched to a worker thread."""
    service = get_tournament_service()

    def list_tournaments_from_worker() -> list[object]:
        assert current_thread() is not main_thread()
        return []

    monkeypatch.setattr(
        service.repository,
        "list_tournaments",
        list_tournaments_from_worker,
    )

    assert await service.list_available_tournaments() == []
