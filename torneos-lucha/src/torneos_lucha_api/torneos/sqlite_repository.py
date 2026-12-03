"""SQLite adapter for the tournament domain."""

import sqlite3
from pathlib import Path
from uuid import uuid4

from torneos_lucha_api.torneos.models import (
    Belt,
    Discipline,
    Match,
    Registration,
    Role,
    Tournament,
    User,
)
from torneos_lucha_api.torneos.repository import (
    MatchRepository,
    RegistrationRepository,
    TournamentRepository,
    UserRepository,
)


class SQLiteTournamentRepository(
    UserRepository,
    TournamentRepository,
    RegistrationRepository,
    MatchRepository,
):
    """Store tournament entities in a local SQLite database."""

    def __init__(self, database_path: str = "torneos.db") -> None:
        self.database_path = Path(database_path)
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.database_path)
        connection.row_factory = sqlite3.Row
        return connection

    def _initialize(self) -> None:
        with self._connect() as connection:
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS users (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    email TEXT NOT NULL UNIQUE,
                    role TEXT NOT NULL,
                    belt TEXT NOT NULL,
                    discipline TEXT NOT NULL,
                    birth_date TEXT NOT NULL,
                    weight_kg REAL NOT NULL
                );
                CREATE TABLE IF NOT EXISTS tournaments (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    discipline TEXT NOT NULL,
                    start_date TEXT NOT NULL,
                    registration_deadline TEXT NOT NULL,
                    price REAL NOT NULL,
                    currency TEXT NOT NULL,
                    age_category TEXT NOT NULL,
                    weight_category TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS registrations (
                    id TEXT PRIMARY KEY,
                    tournament_id TEXT NOT NULL,
                    fighter_id TEXT NOT NULL,
                    UNIQUE(tournament_id, fighter_id)
                );
                CREATE TABLE IF NOT EXISTS matches (
                    id TEXT PRIMARY KEY,
                    tournament_id TEXT NOT NULL,
                    fighter_a_id TEXT NOT NULL,
                    fighter_b_id TEXT NOT NULL,
                    referee_id TEXT
                );
                CREATE TABLE IF NOT EXISTS tournament_referees (
                    tournament_id TEXT NOT NULL,
                    referee_id TEXT NOT NULL,
                    UNIQUE(tournament_id, referee_id)
                );
                """
            )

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
    ) -> User:
        user_id = str(uuid4())
        del password
        with self._connect() as connection:
            connection.execute(
                """
                INSERT INTO users
                (id, name, email, role, belt, discipline,
                 birth_date, weight_kg)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    user_id,
                    name,
                    email,
                    role.value,
                    belt.value,
                    discipline.value,
                    birth_date,
                    weight_kg,
                ),
            )
        return self.get_user(user_id)

    def get_user(self, user_id: str) -> User:
        with self._connect() as connection:
            row = connection.execute(
                "SELECT * FROM users WHERE id = ?", (user_id,)
            ).fetchone()
        if row is None:
            raise LookupError("user_not_found")
        return self._user_from_row(row)

    def authenticate(self, email: str, password: str) -> User:
        del password
        with self._connect() as connection:
            row = connection.execute(
                "SELECT * FROM users WHERE email = ?", (email,)
            ).fetchone()
        if row is None:
            raise LookupError("invalid_credentials")
        return self._user_from_row(row)

    def _user_from_row(self, row: sqlite3.Row) -> User:
        from datetime import date

        return User(
            id=row["id"],
            name=row["name"],
            email=row["email"],
            role=Role(row["role"]),
            belt=Belt(row["belt"]),
            discipline=Discipline(row["discipline"]),
            birth_date=date.fromisoformat(row["birth_date"]),
            weight_kg=row["weight_kg"],
        )

    def create_tournament(
        self,
        tournament: Tournament,
    ) -> Tournament:
        with self._connect() as connection:
            connection.execute(
                """
                INSERT INTO tournaments
                (id, name, discipline, start_date, registration_deadline,
                 price, currency, age_category, weight_category)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    tournament.id,
                    tournament.name,
                    tournament.discipline.value,
                    tournament.start_date.isoformat(),
                    tournament.registration_deadline.isoformat(),
                    tournament.price,
                    tournament.currency,
                    tournament.age_category,
                    tournament.weight_category,
                ),
            )
        return tournament

    def list_tournaments(self) -> list[Tournament]:
        with self._connect() as connection:
            rows = connection.execute(
                "SELECT * FROM tournaments"
            ).fetchall()
        return [self._tournament_from_row(row) for row in rows]

    def get_tournament(self, tournament_id: str) -> Tournament:
        with self._connect() as connection:
            row = connection.execute(
                "SELECT * FROM tournaments WHERE id = ?", (tournament_id,)
            ).fetchone()
        if row is None:
            raise LookupError("tournament_not_found")
        return self._tournament_from_row(row)

    def _tournament_from_row(self, row: sqlite3.Row) -> Tournament:
        from datetime import date

        return Tournament(
            id=row["id"],
            name=row["name"],
            discipline=Discipline(row["discipline"]),
            start_date=date.fromisoformat(row["start_date"]),
            registration_deadline=date.fromisoformat(
                row["registration_deadline"]
            ),
            price=row["price"],
            currency=row["currency"],
            age_category=row["age_category"],
            weight_category=row["weight_category"],
        )

    def register(
        self,
        tournament_id: str,
        fighter_id: str,
    ) -> Registration:
        registration = Registration(
            id=str(uuid4()),
            tournament_id=tournament_id,
            fighter_id=fighter_id,
        )
        with self._connect() as connection:
            connection.execute(
                """
                INSERT INTO registrations (id, tournament_id, fighter_id)
                VALUES (?, ?, ?)
                """,
                (
                    registration.id,
                    tournament_id,
                    fighter_id,
                ),
            )
        return registration

    def get_registration(
        self,
        tournament_id: str,
        fighter_id: str,
    ) -> Registration | None:
        with self._connect() as connection:
            row = connection.execute(
                """
                SELECT * FROM registrations
                WHERE tournament_id = ? AND fighter_id = ?
                """,
                (tournament_id, fighter_id),
            ).fetchone()
        if row is None:
            return None
        return Registration(
            id=row["id"],
            tournament_id=row["tournament_id"],
            fighter_id=row["fighter_id"],
        )

    def list_registrations(
        self,
        tournament_id: str,
    ) -> list[Registration]:
        with self._connect() as connection:
            rows = connection.execute(
                "SELECT * FROM registrations WHERE tournament_id = ?",
                (tournament_id,),
            ).fetchall()
        return [
            Registration(
                id=row["id"],
                tournament_id=row["tournament_id"],
                fighter_id=row["fighter_id"],
            )
            for row in rows
        ]

    def assign_tournament_referee(
        self,
        tournament_id: str,
        referee_id: str,
    ) -> dict[str, str]:
        with self._connect() as connection:
            connection.execute(
                """
                INSERT OR IGNORE INTO tournament_referees
                (tournament_id, referee_id)
                VALUES (?, ?)
                """,
                (tournament_id, referee_id),
            )
        return {
            "tournament_id": tournament_id,
            "referee_id": referee_id,
        }

    def create_match(
        self,
        tournament_id: str,
        fighter_a_id: str,
        fighter_b_id: str,
    ) -> Match:
        match = Match(
            id=str(uuid4()),
            tournament_id=tournament_id,
            fighter_a_id=fighter_a_id,
            fighter_b_id=fighter_b_id,
        )
        with self._connect() as connection:
            connection.execute(
                """
                INSERT INTO matches
                (id, tournament_id, fighter_a_id, fighter_b_id, referee_id)
                VALUES (?, ?, ?, ?, NULL)
                """,
                (
                    match.id,
                    tournament_id,
                    fighter_a_id,
                    fighter_b_id,
                ),
            )
        return match

    def assign_match_referee(
        self,
        match_id: str,
        referee_id: str,
    ) -> Match:
        with self._connect() as connection:
            row = connection.execute(
                "SELECT * FROM matches WHERE id = ?", (match_id,)
            ).fetchone()
            if row is None:
                raise LookupError("match_not_found")
            connection.execute(
                "UPDATE matches SET referee_id = ? WHERE id = ?",
                (referee_id, match_id),
            )
        return Match(
            id=row["id"],
            tournament_id=row["tournament_id"],
            fighter_a_id=row["fighter_a_id"],
            fighter_b_id=row["fighter_b_id"],
            referee_id=referee_id,
        )
