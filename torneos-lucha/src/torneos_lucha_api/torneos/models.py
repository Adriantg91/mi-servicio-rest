"""Typed domain entities and category rules."""

from dataclasses import dataclass
from datetime import date
from enum import Enum


class Role(str, Enum):
    ADMIN = "admin"
    FIGHTER = "luchador"
    REFEREE = "arbitro"


class Discipline(str, Enum):
    JIU_JITSU = "jiu_jitsu"
    JUDO = "judo"


class Belt(str, Enum):
    WHITE = "blanco"
    BLUE = "azul"
    PURPLE = "morado"
    BROWN = "marron"
    BLACK = "negro"


@dataclass(frozen=True)
class AgeCategory:
    name: str
    minimum: int
    maximum: int


AGE_CATEGORIES = (
    AgeCategory("junior", 14, 17),
    AgeCategory("senior", 18, 29),
    AgeCategory("master", 30, 35),
    AgeCategory("master1", 36, 40),
    AgeCategory("master2", 41, 45),
    AgeCategory("master3", 46, 50),
    AgeCategory("master4", 51, 55),
    AgeCategory("master5", 56, 60),
    AgeCategory("master6", 61, 65),
    AgeCategory("master7", 66, 70),
    AgeCategory("master8", 71, 75),
    AgeCategory("master9", 76, 80),
)


@dataclass(frozen=True)
class WeightCategory:
    name: str
    minimum: float
    maximum: float | None


WEIGHT_CATEGORIES = (
    WeightCategory("66_71", 66, 71),
    WeightCategory("72_77", 72, 77),
    WeightCategory("77_82", 77, 82),
    WeightCategory("83_86", 83, 86),
    WeightCategory("87_92", 87, 92),
    WeightCategory("92_96", 92, 96),
    WeightCategory("over_100", 100.01, None),
)


def age_on(birth_date: date, on_date: date) -> int:
    """Return a person's completed years of age on a given date."""
    age = on_date.year - birth_date.year
    if (on_date.month, on_date.day) < (birth_date.month, birth_date.day):
        age -= 1
    return age


@dataclass(frozen=True)
class User:
    id: str
    name: str
    email: str
    role: Role
    belt: Belt
    discipline: Discipline
    birth_date: date
    weight_kg: float


@dataclass(frozen=True)
class Tournament:
    id: str
    name: str
    discipline: Discipline
    start_date: date
    registration_deadline: date
    price: float
    currency: str
    age_category: str
    weight_category: str


@dataclass(frozen=True)
class Registration:
    id: str
    tournament_id: str
    fighter_id: str


@dataclass(frozen=True)
class Match:
    id: str
    tournament_id: str
    fighter_a_id: str
    fighter_b_id: str
    referee_id: str | None = None


def age_category_for(age: int) -> AgeCategory:
    """Return the exact category for an age."""
    for category in AGE_CATEGORIES:
        if category.minimum <= age <= category.maximum:
            return category
    raise ValueError("age_out_of_supported_range")


def weight_category_for(weight: float) -> WeightCategory:
    """Return the exact category for a weight."""
    for category in WEIGHT_CATEGORIES:
        if category.maximum is None:
            if weight >= category.minimum:
                return category
        elif category.minimum <= weight <= category.maximum:
            return category
    raise ValueError("weight_out_of_supported_range")
