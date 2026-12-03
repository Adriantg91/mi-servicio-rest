from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from config import config
from repository.postgres.database import get_db_session
from tickets.auth import require_bearer
from tickets.dependencies import get_ticket_service, get_user_service
from tickets.errors import (
    TicketConflictError,
    TicketNotFoundError,
    UserConflictError,
    UserNotFoundError,
)
from tickets.service import TicketService, UserService
from tickets.schemas import (
    EmailUpdate,
    HealthResponse,
    TicketAssign,
    TicketCreate,
    TicketDeletedResponse,
    TicketListResponse,
    TicketResponse,
    TicketStatusUpdate,
    UserCreate,
    UserResponse,
    UserUpdate,
)


router = APIRouter()


@router.get("/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    return HealthResponse(status="ok")


@router.get("/status/health", response_model=HealthResponse)
async def status_health() -> HealthResponse:
    return HealthResponse(status="healthy")


@router.get("/status/ready", response_model=HealthResponse)
async def status_ready(
    session: Annotated[AsyncSession | None, Depends(get_db_session)],
) -> HealthResponse:
    if config.repository_provider == "postgres":
        if session is None:
            raise HTTPException(
                status_code=503,
                detail="Database unavailable",
            )
        try:
            await session.execute(text("SELECT 1"))
        except SQLAlchemyError as exc:
            raise HTTPException(
                status_code=503,
                detail="Database unavailable",
            ) from exc
    return HealthResponse(status="ready")


@router.get("/tickets", response_model=TicketListResponse)
async def list_tickets(
    _credential: str = Depends(require_bearer),
    ticket_service: TicketService = Depends(get_ticket_service),
) -> TicketListResponse:
    del _credential
    tickets = await ticket_service.list_tickets()
    return TicketListResponse(
        tickets=[TicketResponse.model_validate(ticket) for ticket in tickets]
    )


@router.post("/tickets", status_code=201, response_model=TicketResponse)
async def create_ticket(
    payload: TicketCreate,
    response: Response,
    _credential: str = Depends(require_bearer),
    ticket_service: TicketService = Depends(get_ticket_service),
) -> TicketResponse:
    del _credential
    try:
        ticket = await ticket_service.create_ticket(
            payload.title,
            payload.description,
            payload.requester_id,
        )
        response.headers["Location"] = f"/tickets/{ticket.id}"
        return TicketResponse.model_validate(ticket)
    except TicketNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Requester not found") from exc


@router.get("/tickets/{ticket_id}", response_model=TicketResponse)
async def get_ticket(
    ticket_id: str,
    _credential: str = Depends(require_bearer),
    ticket_service: TicketService = Depends(get_ticket_service),
) -> TicketResponse:
    del _credential
    try:
        ticket = await ticket_service.get_ticket(ticket_id)
        return TicketResponse.model_validate(ticket)
    except TicketNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Ticket not found") from exc


@router.patch("/tickets/{ticket_id}/assign", response_model=TicketResponse)
async def assign_ticket(
    ticket_id: str,
    payload: TicketAssign,
    _credential: str = Depends(require_bearer),
    ticket_service: TicketService = Depends(get_ticket_service),
) -> TicketResponse:
    del _credential
    try:
        ticket = await ticket_service.assign_ticket(
            ticket_id,
            payload.technician_id,
            payload.response,
        )
        return TicketResponse.model_validate(ticket)
    except TicketNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Ticket not found") from exc
    except TicketConflictError as exc:
        raise HTTPException(
            status_code=409,
            detail="Only open tickets can be assigned",
        ) from exc


@router.patch("/tickets/{ticket_id}/status", response_model=TicketResponse)
async def update_ticket_status(
    ticket_id: str,
    payload: TicketStatusUpdate,
    _credential: str = Depends(require_bearer),
    ticket_service: TicketService = Depends(get_ticket_service),
) -> TicketResponse:
    del _credential
    try:
        ticket = await ticket_service.update_status(
            ticket_id,
            payload.status,
            payload.response,
        )
        return TicketResponse.model_validate(ticket)
    except TicketNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Ticket not found") from exc
    except TicketConflictError as exc:
        raise HTTPException(
            status_code=409,
            detail="Ticket cannot transition to the requested status",
        ) from exc


@router.delete(
    "/tickets/{ticket_id}", response_model=TicketDeletedResponse
)
async def delete_ticket(
    ticket_id: str,
    _credential: str = Depends(require_bearer),
    ticket_service: TicketService = Depends(get_ticket_service),
) -> TicketDeletedResponse:
    del _credential
    try:
        ticket_id = await ticket_service.delete_ticket(ticket_id)
        return TicketDeletedResponse(id=ticket_id)
    except TicketNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Ticket not found") from exc


@router.post("/users/{user_id}", status_code=201, response_model=UserResponse)
async def create_user(
    user_id: str,
    payload: UserCreate,
    response: Response,
    _credential: str = Depends(require_bearer),
    user_service: UserService = Depends(get_user_service),
) -> UserResponse:
    del _credential
    try:
        user = await user_service.create_user(user_id, payload.name, payload.email)
    except UserConflictError as exc:
        raise HTTPException(status_code=409, detail="User already exists") from exc
    response.headers["Location"] = f"/users/{user.id}"
    return UserResponse.model_validate(user)


@router.patch("/users/{user_id}/email", response_model=UserResponse)
async def update_user_email(
    user_id: str,
    payload: EmailUpdate,
    _credential: str = Depends(require_bearer),
    user_service: UserService = Depends(get_user_service),
) -> UserResponse:
    del _credential
    try:
        user = await user_service.update_email(user_id, payload.email)
        return UserResponse.model_validate(user)
    except UserNotFoundError as exc:
        raise HTTPException(status_code=404, detail="User not found") from exc


@router.put("/users/{user_id}", response_model=UserResponse)
async def update_user(
    user_id: str,
    payload: UserUpdate,
    _credential: str = Depends(require_bearer),
    user_service: UserService = Depends(get_user_service),
) -> UserResponse:
    del _credential
    try:
        user = await user_service.update_user(user_id, payload.name, payload.email)
    except UserNotFoundError as exc:
        raise HTTPException(status_code=404, detail="User not found") from exc
    return UserResponse.model_validate(user)
