# Empresa Ticket Service

FastAPI REST service for support ticket and user management. PostgreSQL is the
default repository. The in-memory adapter is available for tests or temporary
local use.

## Requirements

- Python 3.12
- A virtual environment

## Setup

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -e ".[dev]"
if (-not (Test-Path .env)) {
    Copy-Item .env.example .env
}
docker compose up -d postgres
.venv\Scripts\python.exe -m alembic upgrade head
```

If `.env` already exists, preserve its secrets and set
`REPOSITORY_PROVIDER=postgres` there.
The example `.env` uses local PostgreSQL settings. Change `DATABASE_URL` and
the `POSTGRES_*` values together if you change the database credentials.
PostgreSQL data is stored in the `postgres_data` Docker volume; do not use
`docker compose down -v` if you want to keep it.

Set at least one bearer token in `.env`:

```text
TICKET_API_TOKENS=test-token
```

## Run

```powershell
.venv\Scripts\python.exe -m uvicorn tickets.main:app --app-dir src --host 127.0.0.1 --port 8000
```

Open:

- Swagger: http://127.0.0.1:8000/docs
- ReDoc: http://127.0.0.1:8000/redoc
- Health: http://127.0.0.1:8000/status/health
- Ready: http://127.0.0.1:8000/status/ready

The ready endpoint checks the PostgreSQL connection when PostgreSQL is active.

Open the ticket dashboard at http://127.0.0.1:8000/ui. The browser asks for
HTTP Basic credentials: use any username and a configured
`TICKET_API_TOKENS` value as the password. Use HTTPS when exposing the dashboard
outside localhost.

Version 1 endpoints use the `/v1` prefix. The original routes remain available
for backward compatibility.

## Ticket Statuses

Tickets may move from `open` to `in_progress`, `resolved`, or `closed`;
from `in_progress` to `resolved` or `closed`; and from `resolved` to `closed`.
Closed tickets cannot be reopened. Create a new ticket for a new incident.

## Authentication

Send the configured token with the HTTP bearer scheme:

```text
Authorization: Bearer test-token
```

## Tests

```powershell
$env:PYTHONPATH="src"
.venv\Scripts\python.exe -m pytest -q
```

## Error Codes

The API uses HTTP 422 for Pydantic validation, 404 for missing resources,
409 for business conflicts, and 500 for unexpected failures. Errors include
`code`, `message`, and `request_id` fields. The `X-Request-ID` response header
contains the same correlation identifier.
