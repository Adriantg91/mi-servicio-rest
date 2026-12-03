"""Tests for request payload validation."""

import pytest
from pydantic import ValidationError

from torneos_lucha_api.torneos.models import Role
from torneos_lucha_api.torneos.schemas import TournamentCreate, UserCreate


def valid_user_payload(**overrides: object) -> dict[str, object]:
    return {
        "name": "Ana",
        "email": "ana@example.com",
        "password": "demo-password",
        "belt": "azul",
        "discipline": "jiu_jitsu",
        "birth_date": "2000-01-01",
        "weight_kg": 75,
        **overrides,
    }


def test_user_schema_rejects_self_assigned_admin_role() -> None:
    with pytest.raises(ValidationError, match="admin_role_cannot_be_self_assigned"):
        UserCreate(**valid_user_payload(role=Role.ADMIN))


def test_user_schema_rejects_invalid_email() -> None:
    with pytest.raises(ValidationError):
        UserCreate(**valid_user_payload(email="invalid-email"))


def test_user_schema_rejects_non_positive_weight() -> None:
    with pytest.raises(ValidationError):
        UserCreate(**valid_user_payload(weight_kg=0))


def test_user_schema_rejects_unknown_fields() -> None:
    with pytest.raises(ValidationError):
        UserCreate(**valid_user_payload(is_admin=True))


def test_tournament_schema_requires_uppercase_currency_code() -> None:
    with pytest.raises(ValidationError):
        TournamentCreate(
            name="Open",
            discipline="judo",
            start_date="2026-08-01",
            registration_deadline="2026-07-01",
            price=25,
            currency="eur",
            age_category="senior",
            weight_category="72_77",
        )
