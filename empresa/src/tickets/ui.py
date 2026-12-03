from pathlib import Path
from typing import Annotated
from urllib.parse import urlencode

from fastapi import APIRouter, Depends, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from fastapi.templating import Jinja2Templates
from pydantic import ValidationError

from tickets.auth import (
    create_ui_csrf_token,
    is_valid_api_token,
    is_valid_ui_csrf_token,
)
from tickets.dependencies import get_ticket_service, get_user_service
from tickets.errors import (
    TicketConflictError,
    TicketNotFoundError,
    UserConflictError,
)
from tickets.models import TicketStatus
from tickets.schemas import TicketCreate, UserCreate
from tickets.service import TicketService, UserService


basic_scheme = HTTPBasic(auto_error=False)
templates = Jinja2Templates(directory=Path(__file__).parent / "templates")
router = APIRouter(prefix="/ui")


async def require_ui_auth(
    credentials: Annotated[
        HTTPBasicCredentials | None,
        Depends(basic_scheme),
    ],
) -> str:
    if credentials is None or not is_valid_api_token(credentials.password):
        raise HTTPException(
            status_code=401,
            detail="Invalid credentials",
            headers={"WWW-Authenticate": 'Basic realm="Ticket management"'},
        )
    return credentials.password.strip()


async def require_ui_csrf(
    api_token: Annotated[str, Depends(require_ui_auth)],
    csrf_token: Annotated[str, Form()],
) -> None:
    if not is_valid_ui_csrf_token(csrf_token):
        raise HTTPException(status_code=403, detail="Invalid form token")


def _dashboard_redirect(message: str, is_error: bool = False) -> RedirectResponse:
    query = urlencode(
        {
            "message": message,
            "message_type": "error" if is_error else "success",
        }
    )
    return RedirectResponse(f"/ui?{query}", status_code=303)


@router.get("", response_class=HTMLResponse)
async def dashboard(
    request: Request,
    ticket_service: Annotated[TicketService, Depends(get_ticket_service)],
    api_token: Annotated[str, Depends(require_ui_auth)],
) -> HTMLResponse:
    return templates.TemplateResponse(
        request=request,
        name="dashboard.html",
        context={
            "tickets": await ticket_service.list_tickets(),
            "statuses": list(TicketStatus),
            "csrf_token": create_ui_csrf_token(api_token),
            "message": request.query_params.get("message"),
            "message_type": request.query_params.get("message_type", "success"),
        },
    )


@router.post("/users", dependencies=[Depends(require_ui_csrf)])
async def create_user_from_ui(
    user_id: Annotated[str, Form(min_length=1, max_length=100)],
    name: Annotated[str, Form()],
    email: Annotated[str, Form()],
    user_service: Annotated[UserService, Depends(get_user_service)],
) -> RedirectResponse:
    try:
        user = UserCreate.model_validate({"name": name, "email": email})
    except ValidationError:
        return _dashboard_redirect("Revisa el nombre y el correo.", True)

    try:
        await user_service.create_user(user_id, user.name, user.email)
    except UserConflictError:
        return _dashboard_redirect("Ese usuario ya existe.", True)
    return _dashboard_redirect(f"Usuario {user_id} creado.")


@router.post("/tickets", dependencies=[Depends(require_ui_csrf)])
async def create_ticket_from_ui(
    title: Annotated[str, Form()],
    description: Annotated[str, Form()],
    requester_id: Annotated[str, Form()],
    ticket_service: Annotated[TicketService, Depends(get_ticket_service)],
) -> RedirectResponse:
    try:
        ticket = TicketCreate.model_validate(
            {
                "title": title,
                "description": description,
                "requester_id": requester_id,
            }
        )
    except ValidationError:
        return _dashboard_redirect("Revisa los datos del ticket.", True)

    try:
        await ticket_service.create_ticket(
            ticket.title,
            ticket.description,
            ticket.requester_id,
        )
    except TicketNotFoundError:
        return _dashboard_redirect("No existe el usuario solicitante.", True)
    return _dashboard_redirect("Ticket creado.")


@router.post(
    "/tickets/{ticket_id}/assign",
    dependencies=[Depends(require_ui_csrf)],
)
async def assign_ticket_from_ui(
    ticket_id: str,
    technician_id: Annotated[str, Form(min_length=1, max_length=100)],
    response: Annotated[str, Form(min_length=1, max_length=4000)],
    ticket_service: Annotated[TicketService, Depends(get_ticket_service)],
) -> RedirectResponse:
    try:
        await ticket_service.assign_ticket(ticket_id, technician_id, response)
    except TicketNotFoundError:
        return _dashboard_redirect("No existe el ticket.", True)
    except TicketConflictError:
        return _dashboard_redirect("Solo se pueden asignar tickets abiertos.", True)
    return _dashboard_redirect("Ticket asignado.")


@router.post(
    "/tickets/{ticket_id}/status",
    dependencies=[Depends(require_ui_csrf)],
)
async def update_ticket_status_from_ui(
    ticket_id: str,
    status: Annotated[TicketStatus, Form()],
    ticket_service: Annotated[TicketService, Depends(get_ticket_service)],
    response: Annotated[str | None, Form()] = None,
) -> RedirectResponse:
    try:
        await ticket_service.update_status(ticket_id, status, response or None)
    except TicketNotFoundError:
        return _dashboard_redirect("No existe el ticket.", True)
    except TicketConflictError:
        return _dashboard_redirect(
            "No se permite esa transición o falta una respuesta.",
            True,
        )
    return _dashboard_redirect("Estado actualizado.")


@router.post(
    "/tickets/{ticket_id}/delete",
    dependencies=[Depends(require_ui_csrf)],
)
async def delete_ticket_from_ui(
    ticket_id: str,
    ticket_service: Annotated[TicketService, Depends(get_ticket_service)],
) -> RedirectResponse:
    try:
        await ticket_service.delete_ticket(ticket_id)
    except TicketNotFoundError:
        return _dashboard_redirect("No existe el ticket.", True)
    return _dashboard_redirect("Ticket eliminado.")
