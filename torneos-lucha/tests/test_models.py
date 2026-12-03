"""Tests for domain entities and category lookup rules."""

from datetime import date

import pytest

from torneos_lucha_api.torneos.models import (
    AGE_CATEGORIES,
    WEIGHT_CATEGORIES,
    age_category_for,
    age_on,
    weight_category_for,
)


@pytest.mark.parametrize(
    ("age", "expected"),
    [
        (14, "junior"),
        (17, "junior"),
        (18, "senior"),
        (29, "senior"),
        (30, "master"),
        (35, "master"),
        (36, "master1"),
        (40, "master1"),
        (41, "master2"),
        (80, "master9"),
    ],
)
def test_age_category_includes_declared_boundaries(
    age: int,
    expected: str,
) -> None:
    assert age_category_for(age).name == expected


@pytest.mark.parametrize("age", [13, 81])
def test_age_category_rejects_unsupported_age(age: int) -> None:
    with pytest.raises(ValueError, match="age_out_of_supported_range"):
        age_category_for(age)


@pytest.mark.parametrize(
    ("weight", "expected"),
    [
        (66, "66_71"),
        (71, "66_71"),
        (72, "72_77"),
        (77, "72_77"),
        (78, "77_82"),
        (82, "77_82"),
        (83, "83_86"),
        (86, "83_86"),
        (87, "87_92"),
        (92, "87_92"),
        (93, "92_96"),
        (96, "92_96"),
        (100.01, "over_100"),
    ],
)
def test_weight_category_includes_declared_boundaries(
    weight: float,
    expected: str,
) -> None:
    assert weight_category_for(weight).name == expected


@pytest.mark.parametrize("weight", [65.9, 96.1, 99, 100])
def test_weight_category_rejects_undefined_ranges(weight: float) -> None:
    with pytest.raises(ValueError, match="weight_out_of_supported_range"):
        weight_category_for(weight)


def test_age_categories_cover_every_age_from_14_through_80() -> None:
    covered_ages = {
        age
        for category in AGE_CATEGORIES
        for age in range(category.minimum, category.maximum + 1)
    }

    assert covered_ages == set(range(14, 81))


def test_weight_category_names_are_unique() -> None:
    names = [category.name for category in WEIGHT_CATEGORIES]

    assert len(names) == len(set(names))


def test_age_on_does_not_increment_before_birth_day() -> None:
    assert age_on(date(2012, 12, 31), date(2026, 6, 15)) == 13


def test_age_on_increments_on_birth_day() -> None:
    assert age_on(date(2012, 6, 15), date(2026, 6, 15)) == 14
