# Framework de Arquitectura para Servicios REST

---

## 1. Introducción y Principios del Framework

### 1.1. Objetivos del Framework

- **Reducir el tiempo de arranque** de nuevos servicios REST en 50%.
- **Asegurar consistencia técnica** y gobernanza arquitectónica entre equipos.
- **Minimizar deuda técnica**, vulnerabilidades de seguridad y riesgos operacionales.
- **Facilitar evolución incremental** sin romper contratos API (backward compatibility).
- **Estandarizar observabilidad** y debugging distribuido.
- **Acelerar onboarding** de desarrolladores nuevos con plantillas predefinidas.

### 1.2. Alcance y Exclusiones

**Incluido:**
- Arquitectura de capas para servicios REST síncronos.
- Patrones de persistencia y acceso a datos.
- Seguridad básica (autenticación, autorización, gestión de secretos).
- Observabilidad e instrumentación local y distribuida.
- Pipeline CI/CD y containerización.
- Testing unitario, integración y security testing.

**Excluido:**
- Configuración cloud específica (AWS, Azure, GCP detalles).
- Orquestación Kubernetes avanzada (Operators, NetworkPolicies).
- Machine Learning, big data o analytics.
- Event Sourcing, CQRS o DDD completo (temas futuros).
- Clientes de escritorio o móvil.

### 1.3. Principios Arquitectónicos

1. **Arquitectura por Dominios (Vertical Slices)** – Organizar por característica de negocio, no por capas técnicas.
2. **Puertos y Adaptadores (Hexagonal)** – Desacoplar dominio de infraestructura.
3. **Asincronía por Defecto** – async/await para I/O sin bloqueos.
4. **Configuración Externalizada** – Variables de entorno, sin secretos en código.
5. **Seguridad desde el Diseño** – Validación temprana, mínimo privilegio, deny-by-default.
6. **Observabilidad Nativa** – Trazas, métricas, logs estructurados desde el inicio.
7. **Testabilidad** – Dependencias inyectables, repositorios sustituibles.
8. **Fail-Fast** – Errores detectados temprano (startup, validación).
9. **Backward Compatibility** – Versionado, deprecación gradual.
10. **Escalabilidad Organizacional** – Múltiples equipos desarrollando dominios en paralelo.

### 1.4. Estándares Corporativos Aplicables

- **Seguridad:** OWASP Top 10, CWE, Zero Trust, GDPR.
- **Código:** PEP 8, type hints obligatorios, docstrings (Google format).
- **Versionado:** Semantic Versioning (MAJOR.MINOR.PATCH).
- **Commits:** Conventional Commits (feat:, fix:, docs:, chore:, test:).
- **Documentación:** Markdown, README obligatorio en cada repo, ADRs para decisiones críticas.
- **Testing:** Mínimo 80% cobertura, pytest, coverage.py.
- **Observabilidad:** OpenTelemetry, Prometheus, logs JSON.
- **CI/CD:** GitHub Actions, SonarQube, SAST, dependency scanning.

---

## 2. Arquitectura General

### 2.1. Estilo Arquitectónico: Clean + Hexagonal

El framework combina **Clean Architecture** y **Hexagonal Pattern** (Ports & Adapters):

**Clean Architecture:**
- Capas concéntricas: independencia de frameworks, BD y I/O.
- Dirección de dependencias: siempre hacia adentro.
- Reglas de negocio en el núcleo, detalles externos en la periferia.

**Hexagonal Pattern:**
- **Puertos:** Contratos/interfaces definidas por el dominio.
- **Adaptadores:** Implementaciones concretas (repositorios, APIs, colas).
- **Ventaja:** Cambiar Genesys por otro proveedor sin tocar lógica de dominio.

**Beneficio práctico:**
```python
# En test: inyectar MailMemoryRepository
# En prod: inyectar MailGenesysRepository
# El servicio no sabe cuál es, solo depend de MailRepository (contrato)
```

### 2.2. Modelo de Capas

```
┌────────────────────────────────────────────────┐
│  Layer 1: API / Entrypoint (FastAPI Routers)  │
│  ↓ Validación básica, orquestación, DTOs      │
├────────────────────────────────────────────────┤
│  Layer 2: Application (Dependencias, Mapeos)  │
│  ↓ Wiring, construcción de servicios          │
├────────────────────────────────────────────────┤
│  Layer 3: Domain (Servicios, Reglas)          │
│  ↓ Lógica de negocio pura, orquestación       │
├────────────────────────────────────────────────┤
│  Layer 4: Repository Contracts (Interfaces)   │
│  ↓ Abstracción, no implementación             │
├────────────────────────────────────────────────┤
│  Layer 5: Infrastructure (Adaptadores)        │
│  ↓ BD, APIs, colas, SDKs de terceros         │
└────────────────────────────────────────────────┘
```

#### 2.2.1. Capa API (Routers FastAPI)

**Responsabilidades:**
- Definir endpoints REST versionados (/v1/mail, /v2/mail).
- Validar entrada básica (payload bien formado).
- Inyectar y orquestar dependencias.
- Traducir excepciones de dominio a respuestas HTTP.
- Documentación automática (OpenAPI/Swagger).

**Restricciones:**
- SIN lógica de negocio compleja.
- SIN queries directas a BD.
- SIN imports de infraestructura específica.

**Estructura:**
```python
from fastapi import APIRouter, Depends, HTTPException, status
from src.mail.schemas import MailCreate, MailResponse
from src.mail.service import MailService
from src.mail.dependencies import get_mail_service

router = APIRouter(prefix="/v1/mail", tags=["mail"])

@router.post("/send", response_model=MailResponse, status_code=status.HTTP_201_CREATED)
async def send_mail(
    mail: MailCreate,
    service: MailService = Depends(get_mail_service),
) -> MailResponse:
    """Send an email through configured provider."""
    try:
        result = await service.send(mail)
        return MailResponse.from_domain(result)
    except InvalidRecipient as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except ExternalServiceError as e:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Service temporarily unavailable")
```

#### 2.2.2. Capa de Servicios (Dominio)

**Responsabilidades:**
- Implementar casos de uso y reglas de negocio.
- Validar reglas complejas que requieren contexto.
- Orquestar repositorios y servicios externos.
- Lanzar excepciones de dominio tipadas.

**Restricciones:**
- Sin HTTP, frameworks o infraestructura.
- Métodos síncronos o async, nunca bloqueantes.
- Totalmente testeable con mocks simples.

**Estructura:**
```python
class MailService:
    def __init__(self, repo: MailRepository, logger: Logger):
        self.repo = repo
        self.logger = logger

    async def send(self, payload: MailCreate) -> Mail:
        """Send email applying business rules."""
        # Validaciones avanzadas
        if await self.is_rate_limited(payload.to):
            raise RateLimitExceeded(f"Too many emails to {payload.to}")
        
        # Lógica de dominio
        mail = Mail.create(payload)
        saved = await self.repo.save(mail)
        
        self.logger.info(f"Email sent to {payload.to}", extra={"mail_id": saved.id})
        return saved
```

#### 2.2.3. Capa de Repositorios (Contratos)

Los repositorios definen **contratos** (interfaces ACL), no implementaciones:

**Ventajas:**
- Cambiar proveedor sin alterar servicios.
- Inyectar mocks en tests.
- Testear sin BD real.

**Estructura:**
```python
from abc import ABC, abstractmethod
from typing import Optional

class MailRepository(ABC):
    """Contract for mail persistence & sending."""
    
    @abstractmethod
    async def save(self, mail: Mail) -> Mail:
        """Persist email and return with ID."""
        pass
    
    @abstractmethod
    async def send(self, mail: Mail) -> Mail:
        """Send email via provider."""
        pass


class MailRepositoryFactory:
    """Factory to select implementation by environment."""
    
    @staticmethod
    def create(config: Config) -> MailRepository:
        if config.MAIL_PROVIDER == "memory":
            return MailMemoryRepository()
        elif config.MAIL_PROVIDER == "genesys":
            return MailGenesysRepository(config.GENESYS_API_KEY)
        else:
            raise ValueError(f"Unknown provider: {config.MAIL_PROVIDER}")
```

#### 2.2.4. Modelos (Entidades de Dominio)

**Tipos de modelos:**

1. **Modelos de Dominio:** Conceptos de negocio (Mail, Identity).
2. **DTOs:** Esquemas para HTTP (MailCreate, MailResponse).
3. **Modelos ORM:** Mapeo a tablas (SQLAlchemy, SQLModel).

**Buenas practicas para modelos de dominio con `@dataclass`:**
- Evitar getters/setters estilo Java (`get_x`, `set_x`) cuando no aportan reglas.
- Exponer atributos publicos directos para datos simples.
- Usar `@property` solo para invariantes, validacion o normalizacion.
- Centralizar invariantes en `__post_init__` para cubrir la creacion de instancia.
- Usar `slots=True` para entidades frecuentes y `frozen=True` en value objects inmutables.

**Separación clara:**
```python
from dataclasses import dataclass, field
from datetime import datetime
from uuid import uuid4


# Domain Model - Reglas de negocio
@dataclass(slots=True)
class Mail:
    id: str
    to: str
    subject: str
    status: MailStatus = MailStatus.DRAFT
    created_at: datetime = field(default_factory=datetime.utcnow)
    sent_at: datetime | None = None
    _body: str = field(repr=False, default="")

    def __post_init__(self) -> None:
        # Reutiliza la validacion del setter para mantener una unica regla.
        self.body = self._body

    @property
    def body(self) -> str:
        return self._body

    @body.setter
    def body(self, value: str) -> None:
        if not value or not value.strip():
            raise InvalidEmailBody("Email body cannot be empty")
        self._body = value.strip()

    @classmethod
    def create(cls, payload: MailCreate) -> "Mail":
        """Factory con validaciones de dominio."""
        if "@" not in payload.to:
            raise InvalidEmail()
        return cls(
            id=str(uuid4()),
            to=payload.to,
            subject=payload.subject,
            _body=payload.body,
        )


# Request DTO
class MailCreate(BaseModel):
    to: EmailStr
    subject: str = Field(min_length=1, max_length=200)
    body: str = Field(max_length=10000)


# Response DTO
class MailResponse(BaseModel):
    id: str
    to: str
    status: str
    
    @staticmethod
    def from_domain(mail: Mail) -> "MailResponse":
        return MailResponse(id=str(mail.id), to=mail.to, status=mail.status.value)
```

### 2.3. Gestión de Dependencias (FastAPI Depends)

Las dependencias conectan capas sin acoplamiento:

**Principios:**
- Cada dependencia resuelve una responsabilidad.
- Las dependencias pueden envolver otras.
- Servicios nunca instancian repositorios directamente.

**Estructura en `dependencies.py`:**
```python
from fastapi import Depends
from src.mail.service import MailService
from src.mail.repository import MailRepositoryFactory

def get_config() -> Config:
    """Singleton de configuración."""
    return Config()

def get_mail_repository(config: Config = Depends(get_config)) -> MailRepository:
    """Factory inyectable."""
    return MailRepositoryFactory.create(config)

async def get_mail_service(
    repo: MailRepository = Depends(get_mail_repository),
) -> MailService:
    """Inyectar servicio con dependencias resueltas."""
    return MailService(repo=repo)
```

**Ventajas:**
- Producción: inyecta Genesys real.
- Testing: inyecta mock.
- Cambiar proveedor: cambio de config, no de código.

### 2.4. Organización de Carpetas

**Estructura recomendada:**

```
src/
├── main.py                          # Ensamblaje FastAPI, middlewares
├── config.py                        # Configuración tipada (Pydantic Settings)
├── app_logging.py                   # Config logging
├── telemetry.py                     # OpenTelemetry setup (API)
├── exceptions.py                    # Excepciones compartidas
├── models.py                        # Modelos transversales
│
├── {dominio}/                       # Módulo por dominio
│   ├── __init__.py
│   ├── router.py                    # FastAPI routers (Layer 1: API)
│   ├── schemas.py                   # Pydantic DTOs
│   ├── service.py                   # Servicios (Layer 3: Dominio)
│   ├── repository.py                # Contratos e inyección (Layer 4)
│   ├── dependencies.py              # Wiring FastAPI (Layer 2)
│   ├── config.py                    # Configuración por dominio
│   ├── exceptions.py                # Excepciones del dominio
│   ├── models.py                    # Modelos de dominio
│   └── metrics.py                   # Métricas específicas
│
├── repository/                      # Implementaciones (Layer 5)
│   ├── memory/
│   │   ├── mail_repository.py
│   │   └── identities_repository.py
│   ├── genesys/
│   │   └── mail_genesys_repository.py
│   └── servicebus/
│       ├── client.py
│       ├── sender.py
│       └── receiver.py
│
├── workers/                         # Consumidores asíncronos
│   ├── telemetry.py                 # OpenTelemetry para workers
│   └── mail/
│       ├── mail_worker.py
│       └── metrics.py
│
└── share/                           # Utilidades compartidas
    ├── logging.py
    └── validation.py

test/
├── conftest.py                      # Fixtures pytest
├── {dominio}/
│   ├── test_service.py              # Unit tests dominio
│   ├── test_router.py               # Integration tests API
│   └── test_repository.py           # Integration tests repo
└── integration/
    └── test_e2e.py                  # End-to-end tests

docker/
├── Dockerfile                       # Imagen producción
├── docker-compose.yml               # Stack local
└── docker-compose.test.yml          # Stack testing

docs/
├── README.md
├── ARCHITECTURE-FRAMEWORK.md        # Este documento
├── ADR/                             # Architecture Decision Records
│   └── 001-hexagonal-pattern.md
└── API/
    └── {dominio}.md                 # Documentación de contratos
```

---

## 3. Diseño de la API

### 3.1. Convenciones REST

**Métodos HTTP:**
- `GET /v1/users/{id}` – Obtener recurso.
- `POST /v1/users` – Crear recurso.
- `PUT /v1/users/{id}` – Reemplazar recurso completo.
- `PATCH /v1/users/{id}` – Actualización parcial.
- `DELETE /v1/users/{id}` – Eliminar recurso.

**Códigos de estado:**
- `200 OK` – Éxito sin cuerpo o con cuerpo.
- `201 Created` – Recurso creado, Location header con URL.
- `204 No Content` – Éxito sin cuerpo (DELETE, algunas PATCH).
- `400 Bad Request` – Validación fallida.
- `401 Unauthorized` – Autenticación requerida.
- `403 Forbidden` – Autorización insuficiente.
- `404 Not Found` – Recurso no existe.
- `409 Conflict` – Violación de regla de negocio.
- `422 Unprocessable Entity` – Validación Pydantic.
- `500 Internal Server Error` – Error no controlado (log, no exponer detalles).
- `503 Service Unavailable` – Dependencia externa caída.

**Estructura de respuesta de error:**
```json
{
  "error": {
    "code": "INVALID_EMAIL",
    "message": "Email format is invalid",
    "details": {
      "field": "to",
      "value": "invalid-email"
    },
    "request_id": "req-12345"  // Trace ID para debugging
  }
}
```

### 3.2. Versionado de APIs

**Estrategia: URL Versioning**

```python
router_v1 = APIRouter(prefix="/v1/mail", tags=["mail"])
router_v2 = APIRouter(prefix="/v2/mail", tags=["mail"])

# V1: Endpoint simple
@router_v1.post("/send")
async def send_mail_v1(mail: MailCreateV1) -> MailResponseV1:
    """Versión 1: respuesta simple."""
    pass

# V2: Endpoint evolucionado
@router_v2.post("/send")
async def send_mail_v2(mail: MailCreateV2) -> MailResponseV2:
    """Versión 2: respuesta con metadata."""
    pass

app.include_router(router_v1)
app.include_router(router_v2)
```

**Deprecación:**
1. Anunciar en documentación y headers.
2. Mantener V1 por mínimo 6 meses.
3. Logar warnings cuando se use V1.
4. Remover en siguiente major version.

```python
@router_v1.post("/send", deprecated=True)
async def send_mail_v1(...):
    """⚠️ Deprecated. Use POST /v2/mail/send instead. Removal date: 2024-12-31"""
    logger.warning("Using deprecated endpoint /v1/mail/send")
    pass
```

### 3.3. Gestión de Errores

**Estrategia en capas:**

1. **Pydantic (Validación HTTP):** 422 Unprocessable Entity.
2. **Dependencias (Autorización):** 401/403.
3. **Servicio (Reglas de negocio):** 400/409.
4. **Infraestructura (Externa):** 503/504.
5. **Desconocido:** 500 (log, sin detalles).

**Excepciones de dominio:**
```python
# En service.py
class RateLimitExceeded(Exception):
    """Límite de rate de emisión excedido."""
    def __init__(self, message: str):
        self.message = message

# En router.py
try:
    result = await service.send(mail)
except RateLimitExceeded as e:
    raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail=str(e))
except ExternalServiceError as e:
    raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE)
except Exception as e:
    logger.exception(f"Unexpected error", extra={"request_id": request.headers.get("X-Request-ID")})
    raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR)
```

### 3.4. Gestión de Validaciones de Entrada (Defense in Depth)

La validación de entrada se aplica en capas para reducir acoplamiento y evitar
duplicidad de reglas.

#### 3.4.1. Capa 1: Esquemas Pydantic (primaria)

Ubicación recomendada: `src/{dominio}/schemas.py`.

Usar para:
- Tipos de datos (str, int, UUID, EmailStr).
- Formatos (regex, email, enums).
- Rangos y longitudes (min/max).
- Campos requeridos/opcionales.

```python
from pydantic import BaseModel, EmailStr, Field, field_validator

class MailCreate(BaseModel):
    to: EmailStr
    subject: str = Field(min_length=1, max_length=200)
    body: str = Field(max_length=10000)

    @field_validator("body")
    @classmethod
    def body_not_empty(cls, value: str) -> str:
        if not value or not value.strip():
            raise ValueError("Email body cannot be empty")
        return value.strip()
```

#### 3.4.2. Capa 2: Dependencias FastAPI (estado externo)

Ubicación recomendada: `src/{dominio}/dependencies.py`.

Usar para:
- Validaciones con estado externo (BD, cache, APIs internas).
- Autenticación y autorización.
- Existencia de recursos.
- Reglas de request-context.

```python
from fastapi import Depends, HTTPException, status

async def valid_recipient_domain(mail: MailCreate) -> MailCreate:
    domain = mail.to.split("@")[1]
    if domain in BLOCKED_DOMAINS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Recipient domain is not allowed",
        )
    return mail
```

#### 3.4.3. Capa 3: Servicio de Dominio (reglas complejas)

Ubicación recomendada: `src/{dominio}/service.py`.

Usar para:
- Reglas multi-paso.
- Límite de tasa y cuotas.
- Orquestación entre múltiples dependencias.
- Reglas de negocio que no pertenecen al contrato HTTP.

```python
async def send_mail(payload: MailCreate, repo: MailRepository) -> MailResponse:
    if await is_rate_limited(payload.to):
        raise RateLimitExceeded()

    if await check_quota_exceeded(payload.to):
        raise QuotaExceeded()

    return await repo.send(payload)
```

#### 3.4.4. Matriz de responsabilidades

- Pydantic Schema: formato, tipo y rangos. Ejemplos: email válido,
    min/max length, required fields.
- Dependencies: estado externo y autorización. Ejemplos: allowlist de
    dominio, permisos, existencia de recurso.
- Service: lógica de negocio compleja. Ejemplos: rate limiting, cuotas,
    validaciones multi-servicio.

#### 3.4.5. Reglas de diseño obligatorias

1. No mover reglas de negocio al router.
2. No repetir la misma validación en más de una capa salvo defensa explícita.
3. Las validaciones en dependencias deben ser no bloqueantes en rutas async.
4. Errores de validación deben mapearse con payload estable y sin fuga interna.

### 3.5. Documentación OpenAPI

**Automática con FastAPI:**
- Swagger UI: `/docs`
- ReDoc: `/redoc`
- OpenAPI JSON: `/openapi.json`

**Anotaciones explícitas:**
```python
@router.post(
    "/send",
    response_model=MailResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Send an email",
    description="Send an email through the configured provider (Genesys, etc)",
    responses={
        201: {"description": "Email sent successfully"},
        400: {"description": "Invalid email format"},
        429: {"description": "Rate limit exceeded"},
        503: {"description": "Service unavailable"},
    },
    tags=["mail"],
)
async def send_mail(
    mail: MailCreate = Body(..., example={"to": "user@example.com", "subject": "test"}),
) -> MailResponse:
    """Send an email."""
    pass
```

### 3.6. Paginación, Filtros y Ordenaciones

**Query parameters estandarizados:**
```python
from pydantic import BaseModel

class PaginationParams(BaseModel):
    skip: int = Query(0, ge=0, description="Number of items to skip")
    limit: int = Query(10, ge=1, le=100, description="Max items per page")

class SortParams(BaseModel):
    sort_by: str = Query("created_at", description="Field to sort by")
    sort_order: str = Query("asc", pattern="^(asc|desc)$", description="Sort order")

@router.get("/list")
async def list_mails(
    pagination: PaginationParams = Depends(),
    sort: SortParams = Depends(),
    to: Optional[str] = Query(None, description="Filter by recipient"),
    status: Optional[str] = Query(None, description="Filter by status"),
) -> PaginatedResponse[MailResponse]:
    """List emails with pagination, sorting and filtering."""
    emails = await service.list_emails(
        skip=pagination.skip,
        limit=pagination.limit,
        sort_by=sort.sort_by,
        sort_order=sort.sort_order,
        to=to,
        status=status,
    )
    return PaginatedResponse(items=[MailResponse.from_domain(m) for m in emails])
```

---

## 4. Modelado de Datos

### 4.1. Tipos de Modelos

#### 4.1.1. Request Models (DTOs de Entrada)

```python
class MailCreate(BaseModel):
    """DTO para crear un email."""
    to: EmailStr
    subject: str = Field(min_length=1, max_length=200)
    body: str = Field(max_length=10000)
    cc: Optional[List[EmailStr]] = None
    bcc: Optional[List[EmailStr]] = None

class Config:
    json_schema_extra = {
        "example": {
            "to": "user@example.com",
            "subject": "Hello",
            "body": "Hello world!",
        }
    }
```

#### 4.1.2. Response Models (DTOs de Salida)

```python
class MailResponse(BaseModel):
    """DTO para respuesta de email."""
    id: str
    to: str
    subject: str
    status: str
    sent_at: Optional[datetime] = None
    created_at: datetime
    
    @staticmethod
    def from_domain(mail: Mail) -> "MailResponse":
        """Mapear desde modelo de dominio."""
        return MailResponse(
            id=str(mail.id),
            to=mail.to,
            subject=mail.subject,
            status=mail.status.value,
            sent_at=mail.sent_at,
            created_at=mail.created_at,
        )
```

#### 4.1.3. Domain Models (Entidades de Dominio)

```python
from dataclasses import dataclass, field
from enum import Enum
from datetime import datetime
from uuid import uuid4

class MailStatus(str, Enum):
    """Estados de un email."""
    DRAFT = "draft"
    SENT = "sent"
    FAILED = "failed"
    DELIVERED = "delivered"

@dataclass(slots=True)
class Mail:
    """Entidad de dominio: Email."""
    id: str
    to: str
    subject: str
    status: MailStatus = MailStatus.DRAFT
    created_at: datetime = field(default_factory=datetime.utcnow)
    sent_at: datetime | None = None
    _body: str = field(repr=False, default="")

    def __post_init__(self) -> None:
        self.body = self._body

    @property
    def body(self) -> str:
        return self._body

    @body.setter
    def body(self, value: str) -> None:
        if not value or not value.strip():
            raise InvalidEmailBody("Email body cannot be empty")
        self._body = value.strip()

    @classmethod
    def create(cls, payload: MailCreate) -> "Mail":
        """Factory method con validaciones de dominio."""
        if not payload.to or "@" not in payload.to:
            raise InvalidEmail("Invalid email format")

        return cls(
            id=str(uuid4()),
            to=payload.to,
            subject=payload.subject,
            _body=payload.body,
            status=MailStatus.DRAFT,
        )

    def mark_sent(self) -> None:
        """Cambiar estado a enviado."""
        if self.status != MailStatus.DRAFT:
            raise InvalidStateTransition(f"Cannot send email with status {self.status}")
        self.status = MailStatus.SENT
        self.sent_at = datetime.utcnow()
```

#### 4.1.4. ORM Models (Mapeo a Base de Datos)

```python
from sqlalchemy.orm import declarative_base, Mapped, mapped_column
from sqlalchemy import String, Text, DateTime

Base = declarative_base()

class MailORM(Base):
    """ORM model para tabla 'mails'."""
    __tablename__ = "mails"
    
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    to: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    subject: Mapped[str] = mapped_column(String(255), nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="draft", index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, index=True)
    sent_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    
    def to_domain(self) -> Mail:
        """Convertir ORM a modelo de dominio."""
        return Mail(
            id=self.id,
            to=self.to,
            subject=self.subject,
            body=self.body,
            status=MailStatus(self.status),
            created_at=self.created_at,
            sent_at=self.sent_at,
        )
    
    @staticmethod
    def from_domain(mail: Mail) -> "MailORM":
        """Convertir modelo de dominio a ORM."""
        return MailORM(
            id=mail.id,
            to=mail.to,
            subject=mail.subject,
            body=mail.body,
            status=mail.status.value,
            created_at=mail.created_at,
            sent_at=mail.sent_at,
        )
```

### 4.2. Mapeo entre Modelos

**Principio: Separación clara de responsabilidades**

```
MailCreate (DTO)  →  Mail (Dominio)  →  MailORM (BD)  →  MailResponse (DTO)
```

**En el router (request → dominio → response):**
```python
@router.post("/send")
async def send_mail(
    mail_create: MailCreate,  # Entra MailCreate
    service: MailService = Depends(get_mail_service),
) -> MailResponse:
    # Convertir MailCreate → Mail
    domain_mail = Mail.create(mail_create)
    
    # Procesar en servicio
    result = await service.send(domain_mail)
    
    # Convertir Mail → MailResponse
    return MailResponse.from_domain(result)
```

**En el repositorio (dominio ↔ BD):**
```python
class MailSQLRepository(MailRepository):
    async def save(self, mail: Mail) -> Mail:
        """Guardar email en BD."""
        # Mail → MailORM
        orm_obj = MailORM.from_domain(mail)
        session.add(orm_obj)
        session.commit()
        
        # MailORM → Mail
        return orm_obj.to_domain()
```

### 4.3. Convenciones de Nomenclatura

**Modelos de Dominio:** Nombres de negocio (Mail, Identity, Document).
**DTOs:** Sufijos claros (`Create`, `Response`, `Update`, `List`).
**ORM:** Sufijo `ORM` o `Model`.
**Excepciones:** Sufijo `Error` o `Exception`.

```python
# ✅ Nombrado correctamente
class MailCreate(BaseModel): pass        # Request DTO
class MailResponse(BaseModel): pass      # Response DTO
class Mail: pass                          # Domain model
class MailORM(Base): pass                # ORM model
class InvalidEmailError(Exception): pass # Exception
class MailRepository(ABC): pass          # Contract/Interface

# ❌ Evitar
class MailDTO: pass                      # Ambiguo
class MailInput: pass                    # Poco claro
class MailModel: pass                    # Qué tipo de modelo?
```

---

## 5. Persistencia y Acceso a Datos

### 5.1. Bases de Datos Soportadas

- **PostgreSQL** – Recomendado para producción.
- **MySQL/MariaDB** – Alternativa compatible.
- **SQLite** – Desarrollo local y testing.
- **In-Memory** – Testing, prototipos (sin persistencia).

### 5.2. ORM Estándar: SQLAlchemy 2.0

**Configuración básica:**
```python
from sqlalchemy import create_engine
from sqlalchemy.dialects.postgresql import URL

# Configuración tipada
class DatabaseConfig(BaseSettings):
    db_host: str = "localhost"
    db_port: int = 5432
    db_name: str = "genesys_service"
    db_user: str
    db_password: str
    db_pool_size: int = 10
    db_echo: bool = False  # SQL logging
    
    @property
    def database_url(self) -> str:
        return f"postgresql://{self.db_user}:{self.db_password}@{self.db_host}:{self.db_port}/{self.db_name}"

# Engine
engine = create_engine(
    config.database_url,
    poolclass=QueuePool,
    pool_size=config.db_pool_size,
    max_overflow=20,
    echo=config.db_echo,
)

# Sesión factory
SessionLocal = sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)
```

### 5.3. Repositorios y Patrones

**Repository Pattern: Interface-based**

```python
# Contrato (repository.py)
class MailRepository(ABC):
    @abstractmethod
    async def save(self, mail: Mail) -> Mail:
        pass
    
    @abstractmethod
    async def get_by_id(self, mail_id: str) -> Optional[Mail]:
        pass
    
    @abstractmethod
    async def list_by_recipient(self, to: str, limit: int, skip: int) -> List[Mail]:
        pass

# Implementación SQL (repository/sql/mail_repository.py)
class MailSQLRepository(MailRepository):
    def __init__(self, session: AsyncSession):
        self.session = session
    
    async def save(self, mail: Mail) -> Mail:
        orm_obj = MailORM.from_domain(mail)
        self.session.add(orm_obj)
        await self.session.commit()
        return orm_obj.to_domain()
    
    async def get_by_id(self, mail_id: str) -> Optional[Mail]:
        result = await self.session.get(MailORM, mail_id)
        return result.to_domain() if result else None
    
    async def list_by_recipient(self, to: str, limit: int, skip: int) -> List[Mail]:
        query = select(MailORM).where(MailORM.to == to).limit(limit).offset(skip)
        results = await self.session.execute(query)
        return [row.to_domain() for row in results.scalars().all()]

# Implementación en memoria (repository/memory/mail_repository.py)
class MailMemoryRepository(MailRepository):
    def __init__(self):
        self.store: Dict[str, Mail] = {}
    
    async def save(self, mail: Mail) -> Mail:
        self.store[mail.id] = mail
        return mail
    
    async def get_by_id(self, mail_id: str) -> Optional[Mail]:
        return self.store.get(mail_id)
    
    async def list_by_recipient(self, to: str, limit: int, skip: int) -> List[Mail]:
        matching = [m for m in self.store.values() if m.to == to]
        return matching[skip : skip + limit]
```

### 5.4. Migraciones: Alembic

**Setup:**
```bash
alembic init alembic  # Crear migraciones
```

**Estructura:**
```
alembic/
├── env.py                  # Configuración engine
├── sqlalchemy_utils.py
├── versions/               # Migraciones numeradas
│   ├── 001_initial_schema.py
│   └── 002_add_status_index.py
└── script.py.mako          # Template para nuevas migraciones
```

**Migración típica:**
```python
# versions/001_initial_schema.py
def upgrade() -> None:
    op.create_table(
        'mails',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('to', sa.String(255), nullable=False, index=True),
        sa.Column('subject', sa.String(255), nullable=False),
        sa.Column('body', sa.Text, nullable=False),
        sa.Column('status', sa.String(20), default='draft', index=True),
        sa.Column('created_at', sa.DateTime, default=datetime.utcnow, index=True),
        sa.Column('sent_at', sa.DateTime, nullable=True),
    )

def downgrade() -> None:
    op.drop_table('mails')
```

**Comandos:**
```bash
alembic current              # Revisión actual
alembic revision --autogenerate -m "Add status index"  # Nueva migración
alembic upgrade head         # Aplicar migraciones
alembic downgrade -1         # Revertir última migración
```

### 5.5. Configuración de Conexiones

**By environment:**
```python
# src/config.py
from pydantic_settings import BaseSettings

class Config(BaseSettings):
    # Database
    DATABASE_URL: str = "sqlite:///./test.db"  # Desarrollo
    DATABASE_POOL_SIZE: int = 5
    DATABASE_MAX_OVERFLOW: int = 10
    
    # ORM logging
    SQL_ECHO: bool = False  # True en development
    
    class Config:
        env_file = ".env"

# .env
DATABASE_URL=postgresql://user:pass@localhost/db
DATABASE_POOL_SIZE=20
SQL_ECHO=false
```

**Inicio seguro:**
```python
# src/main.py
async def lifespan(app: FastAPI):
    # Startup
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)  # O usar Alembic
    yield
    # Shutdown
    await engine.dispose()

app = FastAPI(lifespan=lifespan)
```

---

## 6. Seguridad

### 6.1. Autenticación (JWT, OAuth2, API Keys)

**JWT (JSON Web Tokens):**
```python
from datetime import datetime, timedelta
from jose import jwt, JWTError
from passlib.context import CryptContext

class AuthConfig(BaseSettings):
    SECRET_KEY: str  # Desde env, no hardcode
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30

pwd_context = CryptContext(schemes=["bcrypt"])

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """Crear JWT."""
    to_encode = data.copy()
    expire = datetime.utcnow() + (expires_delta or timedelta(minutes=15))
    to_encode.update({"exp": expire})
    
    return jwt.encode(to_encode, config.SECRET_KEY, algorithm=config.ALGORITHM)

def verify_token(token: str) -> dict:
    """Verificar JWT."""
    try:
        payload = jwt.decode(token, config.SECRET_KEY, algorithms=[config.ALGORITHM])
        return payload
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid token")

# En router
async def get_current_user(token: str = Depends(HTTPBearer())) -> User:
    """Dependencia para autenticación."""
    payload = verify_token(token)
    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(status_code=401)
    return await User Repository.get_by_id(user_id)

@router.get("/protected")
async def protected_route(current_user: User = Depends(get_current_user)):
    return {"user": current_user.id}
```

**OAuth2 (para APIs de terceros):**
```python
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

@router.post("/token")
async def login(form_data: OAuth2PasswordRequestForm = Depends()):
    """Endpoint de login."""
    user = await authenticate_user(form_data.username, form_data.password)
    if not user:
        raise HTTPException(status_code=401, detail="Incorrect credentials")
    
    access_token = create_access_token({"sub": user.id})
    return {"access_token": access_token, "token_type": "bearer"}
```

**API Keys:**
```python
from fastapi.security import APIKeyHeader

api_key_header = APIKeyHeader(name="X-API-Key")

async def verify_api_key(api_key: str = Depends(api_key_header)) -> str:
    """Verificar API key."""
    if api_key != settings.VALID_API_KEY:
        raise HTTPException(status_code=401, detail="Invalid API key")
    return api_key

@router.get("/data")
async def get_data(api_key: str = Depends(verify_api_key)):
    return {"data": "protected"}
```

### 6.2. Autorización / RBAC (Role-Based Access Control)

```python
from enum import Enum

class Role(str, Enum):
    ADMIN = "admin"
    USER = "user"
    GUEST = "guest"

class User:
    id: str
    roles: List[Role]

async def require_admin(current_user: User = Depends(get_current_user)) -> User:
    """Dependencia para requerir role ADMIN."""
    if Role.ADMIN not in current_user.roles:
        raise HTTPException(status_code=403, detail="Admin access required")
    return current_user

@router.delete("/users/{user_id}")
async def delete_user(user_id: str, admin: User = Depends(require_admin)):
    """Solo admins pueden eliminar usuarios."""
    await UserRepository.delete(user_id)
    return {"status": "deleted"}
```

### 6.3. Encriptación y Hashing

**Hash de contraseñas (bcrypt):**
```python
from passlib.context import CryptContext

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def hash_password(password: str) -> str:
    """Hash password con bcrypt."""
    return pwd_context.hash(password)

def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verificar contraseña."""
    return pwd_context.verify(plain_password, hashed_password)
```

**Encriptación de datos en reposo (Fernet):**
```python
from cryptography.fernet import Fernet

cipher_suite = Fernet(settings.ENCRYPTION_KEY)  # Desde env

def encrypt_value(value: str) -> str:
    """Encriptar valor."""
    return cipher_suite.encrypt(value.encode()).decode()

def decrypt_value(encrypted: str) -> str:
    """Desencriptar valor."""
    return cipher_suite.decrypt(encrypted.encode()).decode()

# Usar en model
class User:
    email: str
    ssn_encrypted: str = Field(exclude=True)  # No enviar en respuestas
    
    @property
    def ssn(self) -> str:
        return decrypt_value(self.ssn_encrypted)
```

### 6.4. Protección contra Ataques Comunes

**CORS (Cross-Origin Resource Sharing):**
```python
from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,  # ["https://example.com"]
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["*"],
)
```

**CSRF Protection (para web):**
```python
from fastapi_csrf_protect import CsrfProtect

@router.post("/form")
async def submit_form(csrf_protect: CsrfProtect = Depends()):
    # Validar token CSRF
    pass
```

**Rate Limiting:**
```python
from slowapi import Limiter
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address)
app.state.limiter = limiter

@router.post("/send")
@limiter.limit("5/minute")
async def send_mail(...):
    pass
```

**Prevención de inyección (SQL):**
```python
# ✅ Usar parametrizadas (SQLAlchemy lo hace automático)
query = select(MailORM).where(MailORM.to == to)  # Parametrizado

# ❌ NUNCA concatenar strings
query = f"SELECT * FROM mails WHERE to = '{to}'"  # SQL injection!
```

### 6.5. Gestión Segura de Secretos

**Variables de entorno:**
```bash
# .env (nunca commitear a git)
DATABASE_PASSWORD=secure-secret-123
API_KEY=sk-...
JWT_SECRET=secret-jwt-key
```

```python
from pydantic_settings import BaseSettings

class Config(BaseSettings):
    database_password: str  # Leer de .env
    api_key: str
    jwt_secret: str
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
```

**Secret manager (Producción):**
```python
# Usando AWS Secrets Manager
import json
import boto3

def get_secret(secret_name: str) -> dict:
    """Obtener secreto de AWS Secrets Manager."""
    client = boto3.client("secretsmanager")
    try:
        response = client.get_secret_value(SecretId=secret_name)
        return json.loads(response["SecretString"])
    except Exception as e:
        logger.error(f"Error retrieving secret: {e}")
        raise

# Usar
secret = get_secret("prod/database/credentials")
db_password = secret["password"]
```

**NO LOGUEAR SECRETOS:**
```python
# ❌ MALO
logger.info(f"Connecting to {db_user}:{db_password}@{db_host}")

# ✅ BUENO
logger.info(f"Connecting to {db_user}:***@{db_host}")
```

---

## 7. Observabilidad

### 7.1. Logging Estructurado

**Configuración:**
```python
# src/app_logging.py
import logging
import json
from pythonjsonlogger import jsonlogger

class ContextFilter(logging.Filter):
    """Agregar trace_id y span_id a logs."""
    def filter(self, record):
        record.trace_id = getattr(record, "trace_id", "unknown")
        record.span_id = getattr(record, "span_id", "unknown")
        return True

def setup_logging():
    """Setup logging con formato JSON."""
    logger = logging.getLogger()
    logger.setLevel(logging.INFO)
    
    handler = logging.StreamHandler()
    formatter = jsonlogger.JsonFormatter(
        "%(timestamp)s %(level)s %(name)s %(message)s %(trace_id)s %(span_id)s"
    )
    handler.setFormatter(formatter)
    logger.addHandler(handler)
    logger.addFilter(ContextFilter())
    
    return logger

# En main.py
logger = setup_logging()
```

**Uso en servicios:**
```python
class MailService:
    def __init__(self, logger: Logger):
        self.logger = logger
    
    async def send(self, mail: MailCreate) -> Mail:
        self.logger.info(
            "Sending email",
            extra={
                "to": mail.to,
                "subject": mail.subject,
                "trace_id": request.headers.get("X-Trace-ID"),
            }
        )
        
        # ❌ NUNCA loguear PII
        # self.logger.info(f"Email body: {mail.body}")
        
        # ✅ BIEN: Loguear solo metadata
        self.logger.info("Email processed", extra={"size_bytes": len(mail.body)})
```

### 7.2. Tracing Distribuido: OpenTelemetry

**Configuración:**
```python
# src/telemetry.py
from opentelemetry import trace, metrics
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from opentelemetry.exporter.otlp.proto.grpc.metric_exporter import OTLPMetricExporter
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.instrumentation.sqlalchemy import SQLAlchemyInstrumentor

def init_tracing():
    """Inicializar OpenTelemetry."""
    # Trace exporter
    trace_exporter = OTLPSpanExporter(
        endpoint=settings.OTEL_EXPORTER_OTLP_ENDPOINT
    )
    trace.set_tracer_provider(TracerProvider())
    trace.get_tracer_provider().add_span_processor(
        BatchSpanProcessor(trace_exporter)
    )
    
    # Instrumentación automática
    FastAPIInstrumentor.instrument_app(app)
    SQLAlchemyInstrumentor().instrument()
    
    return trace.get_tracer(__name__)

tracer = init_tracing()
```

**Spans personalizados:**
```python
@router.post("/send")
async def send_mail(mail: MailCreate):
    with tracer.start_as_current_span("send_mail") as span:
        span.set_attribute("mail.to", mail.to)
        span.set_attribute("mail.size", len(mail.body))
        
        result = await service.send(mail)
        
        span.set_attribute("mail.status", result.status.value)
        return MailResponse.from_domain(result)
```

### 7.3. Métricas: Prometheus

**Configuración:**
```python
# src/mail/metrics.py
from prometheus_client import Counter, Histogram, Gauge

emails_sent_total = Counter(
    "emails_sent_total",
    "Total emails sent",
    ["status", "provider"],
)

email_processing_seconds = Histogram(
    "email_processing_seconds",
    "Email processing time",
    buckets=[0.1, 0.5, 1.0, 2.0, 5.0],
)

pending_emails_gauge = Gauge(
    "pending_emails",
    "Number of pending emails",
)
```

**Uso:**
```python
class MailService:
    async def send(self, mail: MailCreate) -> Mail:
        with email_processing_seconds.time():
            try:
                result = await self.repo.send(mail)
                emails_sent_total.labels(
                    status="success",
                    provider=settings.MAIL_PROVIDER
                ).inc()
                return result
            except Exception as e:
                emails_sent_total.labels(
                    status="failed",
                    provider=settings.MAIL_PROVIDER
                ).inc()
                raise
```

**Endpoint para Prometheus:**
```python
from prometheus_client import generate_latest, CONTENT_TYPE_LATEST

@app.get("/metrics")
async def metrics():
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)
```

### 7.4. Health Checks

```python
@app.get("/status/health", tags=["status"])
async def health_check() -> dict:
    """Liveness probe (¿está el proceso corriendo?)."""
    return {"status": "healthy"}

@app.get("/status/ready", tags=["status"])
async def readiness_check() -> dict:
    """Readiness probe (¿está listo para servir?)."""
    try:
        # Verificar BD
        async with SessionLocal() as session:
            await session.execute(select(1))
        
        # Verificar dependencias externas
        # await check_genesys_api()
        
        return {"status": "ready", "timestamp": datetime.utcnow().isoformat()}
    except Exception as e:
        logger.error(f"Readiness check failed: {e}")
        raise HTTPException(status_code=503, detail="Service not ready")
```

### 7.5. Correlación de Peticiones

**Middleware para trace correlation:**
```python
from uuid import uuid4
import contextvars

trace_id_var: ContextVar[str] = ContextVar("trace_id")
span_id_var: ContextVar[str] = ContextVar("span_id")

@app.middleware("http")
async def trace_correlation_middleware(request: Request, call_next):
    """Correlacionar peticiones con IDs únicos."""
    trace_id = request.headers.get("X-Trace-ID", str(uuid4()))
    span_id = request.headers.get("X-Span-ID", str(uuid4()))
    
    # Guardar en contexto para logs
    trace_id_var.set(trace_id)
    span_id_var.set(span_id)
    
    # Pasar en response headers
    response = await call_next(request)
    response.headers["X-Trace-ID"] = trace_id
    response.headers["X-Span-ID"] = span_id
    
    return response

# Usar en logs
logger.info("Request started", extra={
    "trace_id": trace_id_var.get(),
    "span_id": span_id_var.get(),
})
```

---

## 8. Gestión de Configuración

### 8.1. Configuración por Entorno

**Estructura:**
```
config/
├── base.py          # Configuración común
├── development.py   # Configuración desarrollo
├── testing.py       # Testing
└── production.py    # Producción
```

**En base.py:**
```python
from pydantic_settings import BaseSettings
from typing import Optional

class BaseConfig(BaseSettings):
    APP_NAME: str = "genesys-service"
    LOG_LEVEL: str = "INFO"
    ENVIRONMENT: str = "development"
    
    # Database
    DATABASE_URL: str
    DATABASE_POOL_SIZE: int = 5
    
    # Security
    SECRET_KEY: str
    ALGORITHM: str = "HS256"
    
    # OTEL
    OTEL_ENABLED: bool = True
    OTEL_EXPORTER_OTLP_ENDPOINT: str = "http://localhost:4317"
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
```

**En production.py:**
```python
from config.base import BaseConfig

class ProductionConfig(BaseConfig):
    ENVIRONMENT: str = "production"
    LOG_LEVEL: str = "WARNING"
    DATABASE_POOL_SIZE: int = 20
    DEBUG: bool = False
    OTEL_ENABLED: bool = True
```

### 8.2. Variables de Entorno

**.env.example (commitear al repo):**
```
# APP
ENVIRONMENT=development
LOG_LEVEL=INFO

# DATABASE
DATABASE_URL=postgresql://user:pass@localhost:5432/genesys_service

# SECURITY
SECRET_KEY=change-me-in-production
JWT_SECRET=change-me-in-production

# MAIL
MAIL_PROVIDER=memory  # ou 'genesys'
GENESYS_API_KEY=your-key

# OTEL
OTEL_EXPORTER_OTLP_ENDPOINT=http://localhost:4317
```

**.env (NO commitear):**
```bash
# Add to .gitignore
.env
.env.local
.env.*.local
```

### 8.3. Profiles (dev, test, prod)

**Seleccionar configuración por env:**
```python
import os
from config.base import BaseConfig
from config.development import DevelopmentConfig
from config.testing import TestingConfig
from config.production import ProductionConfig

def get_config() -> BaseConfig:
    """Factory para seleccionar config."""
    env = os.getenv("ENVIRONMENT", "development")
    
    configs = {
        "development": DevelopmentConfig,
        "testing": TestingConfig,
        "production": ProductionConfig,
    }
    
    return configs[env]()

config = get_config()
```

**En main.py:**
```python
from src.config import get_config

config = get_config()

if config.DEBUG:
    logger.setLevel(logging.DEBUG)
```

### 8.4. Configuración Tipada (Pydantic Settings)

```python
from pydantic import Field, validator
from pydantic_settings import BaseSettings

class MailConfig(BaseSettings):
    """Configuración tipada del dominio mail."""
    
    MAIL_PROVIDER: str = Field(default="memory", pattern="^(memory|genesys|sendgrid)$")
    MAIL_DEFAULT_FROM: EmailStr = Field(default="noreply@example.com")
    MAIL_TIMEOUT_SECONDS: int = Field(default=10, ge=1, le=300)
    MAIL_RATE_LIMIT_PER_MINUTE: int = Field(default=100, ge=1)
    
    @validator("MAIL_PROVIDER")
    @classmethod
    def provider_must_be_valid(cls, v: str) -> str:
        allowed = ["memory", "genesys", "sendgrid"]
        if v not in allowed:
            raise ValueError(f"Provider must be one of {allowed}, got {v}")
        return v
    
    class Config:
        env_prefix = "MAIL_"
        env_file = ".env"
```

---

## 9. Pruebas y Calidad

### 9.1. Testing Unitario (pytest)

**Estructura:**
```
test/
├── conftest.py          # Fixtures globales
├── mail/
│   ├── test_service.py
│   ├── test_router.py
│   └── test_repository.py
└── identities/
    └── test_service.py
```

**Ejemplo unit test con mock:**
```python
# test/mail/test_service.py
import pytest
from unittest.mock import AsyncMock, MagicMock
from src.mail.service import MailService
from src.mail.repository import MailRepository

@pytest.fixture
def mock_repository() -> MailRepository:
    """Mock del repositorio."""
    repo = AsyncMock(spec=MailRepository)
    return repo

@pytest.fixture
def mail_service(mock_repository) -> MailService:
    """Servicio con repo mockeado."""
    logger = MagicMock()
    return MailService(repo=mock_repository, logger=logger)

@pytest.mark.asyncio
async def test_send_mail_success(mail_service, mock_repository):
    """Test case: envío exitoso."""
    # Arrange
    mail_create = MailCreate(to="user@example.com", subject="Test", body="Test body")
    expected_mail = Mail(id="123", to="user@example.com", ...)
    mock_repository.save.return_value = expected_mail
    
    # Act
    result = await mail_service.send(mail_create)
    
    # Assert
    assert result.id == "123"
    assert result.to == "user@example.com"
    mock_repository.save.assert_called_once()

@pytest.mark.asyncio
async def test_send_mail_rate_limit(mail_service):
    """Test case: rate limit excedido."""
    # Arrange
    mail_create = MailCreate(to="spam@example.com", ...)
    mail_service.is_rate_limited = AsyncMock(return_value=True)
    
    # Act & Assert
    with pytest.raises(RateLimitExceeded):
        await mail_service.send(mail_create)
```

### 9.2. Testing de Integración

**Test con cliente HTTP:**
```python
# test/mail/test_router.py
import pytest
from fastapi.testclient import TestClient
from src.main import app
from src.repository.memory import MailMemoryRepository

@pytest.fixture
def client():
    """Cliente HTTP para testing."""
    return TestClient(app)

@pytest.fixture
def mock_mail_repo():
    """Repositorio en memoria para testing."""
    return MailMemoryRepository()

def test_send_mail_endpoint(client, mock_mail_repo, monkeypatch):
    """Test endpoint POST /v1/mail/send."""
    # Inyectar mock
    monkeypatch.setattr("src.mail.dependencies.get_mail_repository", lambda: mock_mail_repo)
    
    # Act
    response = client.post(
        "/v1/mail/send",
        json={
            "to": "user@example.com",
            "subject": "Test",
            "body": "Test body"
        }
    )
    
    # Assert
    assert response.status_code == 201
    data = response.json()
    assert data["to"] == "user@example.com"
    assert data["status"] == "draft"
```

### 9.3. Contract Testing

```python
# test/mail/test_contracts.py
"""Tests para verificar contratos de API."""

def test_send_mail_response_schema(client):
    """Verificar que respuesta cumple contrato OpenAPI."""
    response = client.post("/v1/mail/send", json={...})
    
    # Response debe tener estos campos
    assert "id" in response.json()
    assert "to" in response.json()
    assert "status" in response.json()
    
    # Tipos correctos
    assert isinstance(response.json()["id"], str)
    assert isinstance(response.json()["to"], str)

def test_error_response_format(client):
    """Verificar formato de errores."""
    response = client.post("/v1/mail/send", json={"to": "invalid-email"})
    
    assert response.status_code == 422
    error = response.json()
    assert "detail" in error
```

### 9.4. Fixtures y Mocking

```python
# test/conftest.py
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from unittest.mock import AsyncMock

@pytest.fixture(scope="session")
def db():
    """BD de testing."""
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    yield engine
    engine.dispose()

@pytest.fixture
def db_session(db):
    """Sesión de BD aislada por test."""
    connection = db.connect()
    transaction = connection.begin()
    session = sessionmaker(bind=connection)()
    
    yield session
    
    session.close()
    transaction.rollback()
    connection.close()

@pytest.fixture
def mock_external_api():
    """Mock de API externa."""
    return AsyncMock()
```

### 9.5. Cobertura

**Configuración en pyproject.toml:**
```toml
[tool.pytest.ini_options]
testpaths = ["test"]
addopts = "--cov=src --cov-report=html --cov-report=term-missing --cov-fail-under=80"

[tool.coverage.run]
branch = true
source = ["src"]
omit = [
    "*/tests/*",
    "*/__main__.py",
]

[tool.coverage.report]
exclude_lines = [
    "pragma: no cover",
    "def __repr__",
    "if __name__ == .__main__.:",
    "if TYPE_CHECKING:",
]
```

**Ejecutar:**
```bash
pytest --cov=src --cov-report=html
open htmlcov/index.html
```

### 9.6. Linting y Formateo

**Configuración en pyproject.toml:**
```toml
[tool.black]
line-length = 88
target-version = ['py311']

[tool.isort]
profile = "black"
line_length = 88

[tool.pylint]
disable = ["C0114", "C0116"]  # Ignorar docstrings sin docstrings

[tool.mypy]
python_version = "3.11"
warn_return_any = true
warn_unused_configs = true
disallow_untyped_defs = true
```

**Comandos:**
```bash
black src test         # Formatear
isort src test         # Ordenar imports
pylint src             # Linting
mypy src               # Type checking
```

---

## 10. Performance y Optimizaciones

### 10.1. Concurrencia (async/await)

**Patrón en FastAPI:**
```python
# ✅ BUENO: async/await para I/O
@router.get("/users")
async def list_users(
    session: AsyncSession = Depends(get_session),
) -> List[UserResponse]:
    """Operación I/O no bloquea otros requests."""
    result = await session.execute(select(User))
    return [UserResponse.from_orm(u) for u in result.scalars().all()]

# ❌ MALO: Bloqueante (sincrónico)
@router.get("/users")
def list_users(session: Session = Depends(get_session)) -> List[UserResponse]:
    result = session.query(User).all()  # Bloquea
    return [UserResponse.from_orm(u) for u in result]
```

**Paralelizar operaciones:**
```python
import asyncio

async def send_emails_batch(recipients: List[str]):
    """Enviar emails en paralelo."""
    tasks = [
        send_single_email(to=recipient)
        for recipient in recipients
    ]
    results = await asyncio.gather(*tasks)  # Ejecutar en paralelo
    return results
```

### 10.2. Caching (Redis)

**Configuración:**
```python
import aioredis
from functools import wraps

class RedisCache:
    def __init__(self, redis: aioredis.Redis):
        self.redis = redis
    
    async def get(self, key: str):
        value = await self.redis.get(key)
        return json.loads(value) if value else None
    
    async def set(self, key: str, value: any, ttl: int = 3600):
        await self.redis.setex(key, ttl, json.dumps(value))
    
    async def delete(self, key: str):
        await self.redis.delete(key)

# En service
class MailService:
    def __init__(self, cache: RedisCache):
        self.cache = cache
    
    async def get_user_email_quota(self, user_id: str) -> int:
        """Con cache de 1 hora."""
        cache_key = f"user:{user_id}:email_quota"
        
        # Intentar desde cache
        cached = await self.cache.get(cache_key)
        if cached:
            return cached
        
        # Si no, calcular y cachear
        quota = await self._calculate_quota(user_id)
        await self.cache.set(cache_key, quota, ttl=3600)
        
        return quota
```

### 10.3. Rate Limiting

```python
from slowapi import Limiter
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address)
app.state.limiter = limiter

# Rate limit global
@router.post("/send")
@limiter.limit("10/minute")  # 10 envíos por minuto
async def send_mail(...):
    pass

# Rate limit por usuario
@router.post("/send")
async def send_mail(
    current_user: User = Depends(get_current_user),
    request: Request,
):
    # Custom rate limit
    key = f"user:{current_user.id}:emails"
    count = await redis.incr(key)
    if count == 1:
        await redis.expire(key, 60)
    
    if count > 100:  # 100 por minuto
        raise HTTPException(status_code=429, detail="Too many emails")
```

### 10.4. Streaming y Cargas Grandes

```python
from fastapi.responses import StreamingResponse
import io

@router.get("/export")
async def export_emails(format: str = "csv") -> StreamingResponse:
    """Exportar emails sin cargar todo en memoria."""
    
    async def generate():
        buffer = io.StringIO()
        writer = csv.DictWriter(buffer, fieldnames=["id", "to", "subject"])
        writer.writeheader()
        
        async for mail in stream_emails_from_db():
            writer.writerow(mail.dict())
            yield buffer.getvalue()
            buffer.truncate(0)
            buffer.seek(0)
    
    return StreamingResponse(
        generate(),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=export.csv"}
    )

@router.post("/upload")
async def upload_file(file: UploadFile = File(...)):
    """Subir archivo sin cargar todo en memoria."""
    CHUNK_SIZE = 1024 * 1024  # 1MB chunks
    
    while chunk := await file.read(CHUNK_SIZE):
        # Procesar chunk
        pass
    
    return {"filename": file.filename}
```

### 10.5. Benchmarking

```python
import time
import asyncio

async def benchmark_send_email(iterations: int = 100):
    """Medir performance de envío."""
    start = time.time()
    
    for i in range(iterations):
        mail = MailCreate(to=f"user{i}@example.com", subject="test", body="test")
        await mail_service.send(mail)
    
    elapsed = time.time() - start
    throughput = iterations / elapsed
    
    print(f"Tiempo total: {elapsed:.2f}s")
    print(f"Throughput: {throughput:.2f} emails/s")
    print(f"Latencia promedio: {(elapsed/iterations)*1000:.2f}ms")

# Ejecutar
asyncio.run(benchmark_send_email(iterations=1000))
```

---

## 11. Mensajería y Eventos (Opcional)

### 11.1. Integración con Colas (Azure Service Bus, Kafka, RabbitMQ)

**Azure Service Bus:**
```python
from azure.servicebus import ServiceBusClient, ServiceBusMessage

class ServiceBusSender:
    def __init__(self, connection_string: str, queue_name: str):
        self.client = ServiceBusClient.from_connection_string(connection_string)
        self.queue_name = queue_name
    
    async def send_message(self, message: dict):
        """Enviar mensaje a cola."""
        async with self.client.get_queue_sender(self.queue_name) as sender:
            await sender.send_message(
                ServiceBusMessage(
                    json.dumps(message),
                    correlation_id=str(uuid4()),
                )
            )

# En servicio
class MailService:
    def __init__(self, bus_sender: ServiceBusSender):
        self.bus_sender = bus_sender
    
    async def queue_email(self, mail: Mail):
        """Encolar email para procesamiento asíncrono."""
        await self.bus_sender.send_message({
            "type": "mail.send",
            "data": {
                "id": mail.id,
                "to": mail.to,
                "subject": mail.subject,
                "body": mail.body,
            }
        })
```

### 11.2. Pub/Sub

```python
# sender.py
class MailEventPublisher:
    def __init__(self, bus_sender: ServiceBusSender):
        self.sender = bus_sender
    
    async def publish_email_sent(self, mail: Mail):
        """Publicar evento: email enviado."""
        await self.sender.send_message({
            "type": "mail.sent",
            "timestamp": datetime.utcnow().isoformat(),
            "data": MailResponse.from_domain(mail).dict(),
        })
    
    async def publish_email_failed(self, mail: Mail, error: str):
        """Publicar evento: email falló."""
        await self.sender.send_message({
            "type": "mail.failed",
            "timestamp": datetime.utcnow().isoformat(),
            "data": {
                "id": mail.id,
                "error": error,
            }
        })

# receiver.py (subscriber)
class EventConsumer:
    def __init__(self, bus_receiver, handlers: Dict[str, Callable]):
        self.receiver = bus_receiver
        self.handlers = handlers
    
    async def consume(self):
        """Consumir eventos."""
        async with self.receiver as receiver:
            async for message in receiver:
                event_type = message.body.get("type")
                handler = self.handlers.get(event_type)
                
                if handler:
                    try:
                        await handler(message.body["data"])
                        await message.complete()
                    except Exception as e:
                        logger.error(f"Handler failed: {e}")
                        await message.abandon()  # Reintentar después
                        
                else:
                    await message.deadletter(reason="Unknown event type")
```

### 11.3. Workers Asíncronos

```python
# src/workers/mail/mail_worker.py
import asyncio
from src.mail.service import MailService
from src.repository import ServiceBusReceiver

class MailWorker:
    def __init__(self, service: MailService, receiver: ServiceBusReceiver):
        self.service = service
        self.receiver = receiver
    
    async def process_messages(self):
        """Consumir y procesar mensajes indefinidamente."""
        while True:
            try:
                async with self.receiver.client.get_queue_receiver(self.receiver.queue_name) as receiver:
                    async for message in receiver:
                        body = json.loads(message.body)
                        
                        try:
                            await self.process_message(body)
                            await message.complete()
                            logger.info(f"Message processed: {body.get('type')}")
                        except Exception as e:
                            logger.error(f"Error processing message: {e}")
                            await message.abandon()  # Reintentar
            
            except Exception as e:
                logger.error(f"Consumer error: {e}")
                await asyncio.sleep(5)  # Esperar antes de reconectar
    
    async def process_message(self, message: dict):
        """Procesar mensaje específico."""
        message_type = message.get("type")
        
        if message_type == "mail.send":
            mail_data = message["data"]
            mail = Mail(**mail_data)
            await self.service.send(mail)
        
        elif message_type == "mail.retry":
            # Reintentar mail fallido
            mail_data = message["data"]
            mail = Mail(**mail_data)
            await self.service.send(mail)

# src/workers/main.py
async def main():
    """Punto de entrada del worker."""
    logger.info("Starting mail worker")
    worker = MailWorker(
        service=MailService(...),
        receiver=ServiceBusReceiver(...),
    )
    await worker.process_messages()

if __name__ == "__main__":
    asyncio.run(main())
```

---

## 12. DevOps y Entrega Continua

### 12.1. Pipelines CI/CD (GitHub Actions)

```yaml
# .github/workflows/ci.yml
name: CI

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      
      - name: Set up Python
        uses: actions/setup-python@v4
        with:
          python-version: "3.11"
      
      - name: Install dependencies
        run: |
          python -m pip install --upgrade pip
          pip install -e ".[dev]"
      
      - name: Format check (black)
        run: black --check src test
      
      - name: Import sorting (isort)
        run: isort --check-only src test
      
      - name: Type checking (mypy)
        run: mypy src
      
      - name: Linting (pylint)
        run: pylint src
      
      - name: Tests with coverage
        run: pytest --cov=src --cov-fail-under=80
      
      - name: SonarQube scan
        uses: SonarSource/sonarcloud-github-action@master
        env:
          GITHUB_TOKEN: ${{ secrets.GITHUB_TOKEN }}
          SONAR_TOKEN: ${{ secrets.SONAR_TOKEN }}
      
      - name: Security scan (bandit)
        run: bandit -r src -ll || true
```

### 12.2. Deploy (Docker, Kubernetes, Helm)

**Dockerfile:**
```dockerfile
# Multi-stage build
FROM python:3.11-slim as builder

WORKDIR /build
COPY pyproject.toml poetry.lock ./
RUN pip install poetry && poetry export -f requirements.txt > requirements.txt

FROM python:3.11-slim as runtime

WORKDIR /app
COPY --from=builder /build/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY src ./src
COPY README.md .

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD python -c "import requests; requests.get('http://localhost:8000/status/health')"

CMD ["uvicorn", "src.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

**docker-compose.yml:**
```yaml
version: "3.8"

services:
  api:
    build: .
    ports:
      - "8000:8000"
    environment:
      - DATABASE_URL=postgresql://user:pass@db:5432/genesys
      - OTEL_EXPORTER_OTLP_ENDPOINT=http://otel-collector:4317
    depends_on:
      - db
      - otel-collector
  
  db:
    image: postgres:15
    environment:
      - POSTGRES_USER=user
      - POSTGRES_PASSWORD=pass
      - POSTGRES_DB=genesys
    volumes:
      - postgres_data:/var/lib/postgresql/data
  
  otel-collector:
    image: otel/opentelemetry-collector:latest
    ports:
      - "4317:4317"
    volumes:
      - ./otel-collector-config.yaml:/etc/ocel/config.yaml

volumes:
  postgres_data:
```

### 12.3. Gestión de Secretos

```yaml
# .github/workflows/deploy.yml
name: Deploy

on:
  push:
    branches: [main]

jobs:
  deploy:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      
      - name: Deploy to production
        env:
          DATABASE_PASSWORD: ${{ secrets.PROD_DATABASE_PASSWORD }}
          API_KEY: ${{ secrets.PROD_API_KEY }}
        run: |
          # Deploy script con secretos
          ./scripts/deploy.sh
```

### 12.4. Versionado Semántico

**Crear release:**
```bash
# En main branch
git tag -a v1.2.3 -m "Release version 1.2.3"
git push origin v1.2.3
```

**.github/workflows/release.yml:**
```yaml
name: Release

on:
  push:
    tags:
      - 'v*'

jobs:
  release:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      
      - name: Create Release
        uses: actions/create-release@v1
        env:
          GITHUB_TOKEN: ${{ secrets.GITHUB_TOKEN }}
        with:
          tag_name: ${{ github.ref }}
          release_name: Release ${{ github.ref }}
          body: |
            # Version ${{ github.ref }}
            
            ## Changes
            - [See CHANGELOG](./CHANGELOG.md)
      
      - name: Build and push Docker image
        run: |
          docker build -t myrepo/genesys-service:${{ github.ref_name }} .
          docker push myrepo/genesys-service:${{ github.ref_name }}
```

---

## 13. Plantillas y Generadores

### 13.1. Cookiecutter

**Estructura de template:**
```
cookiecutter-fastapi-service/
├── cookiecutter.json
└── {{cookiecutter.project_slug}}/
    ├── src/
    │   ├── main.py
    │   ├── config.py
    │   └── {{cookiecutter.domain}}/
    │       ├── router.py
    │       ├── service.py
    │       └── repository.py
    ├── test/
    ├── docker/
    ├── pyproject.toml
    └── README.md
```

**cookiecutter.json:**
```json
{
    "project_name": "My FastAPI Service",
    "project_slug": "{{ cookiecutter.project_name.lower().replace(' ', '_') }}",
    "description": "A FastAPI service",
    "domain": "items",
    "author_name": "Your Name",
    "python_version": "3.11"
}
```

**Uso:**
```bash
cookiecutter https://github.com/yourorg/cookiecutter-fastapi-service
```

### 13.2. Generadores de Endpoints

**Script Python para generar CRUD:**
```python
# scripts/generate_crud.py
import argparse
from pathlib import Path

def generate_crud(domain: str, fields: List[str]):
    """Generar CRUD completo para un dominio."""
    
    # Generar models.py
    models_content = f"""
class {domain.capitalize()}:
    id: str
    {chr(10).join([f'{field}: str' for field in fields])}
"""
    
    # Generar schemas.py
    schemas_content = f"""
class {domain.capitalize()}Create(BaseModel):
    {chr(10).join([f'{field}: str' for field in fields])}

class {domain.capitalize()}Response(BaseModel):
    id: str
    {chr(10).join([f'{field}: str' for field in fields])}
"""
    
    # Generar router.py
    router_content = f"""
from fastapi import APIRouter

router = APIRouter(prefix="/v1/{domain}", tags=["{domain}"])

@router.post("/", response_model={domain.capitalize()}Response)
async def create(item: {domain.capitalize()}Create):
    pass

@router.get("/{{id}}")
async def get(id: str):
    pass
"""
    
    # Escribir archivos
    domain_dir = Path(f"src/{domain}")
    domain_dir.mkdir(parents=True, exist_ok=True)
    
    (domain_dir / "models.py").write_text(models_content)
    (domain_dir / "schemas.py").write_text(schemas_content)
    (domain_dir / "router.py").write_text(router_content)

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("domain")
    parser.add_argument("--fields", nargs="+", default=["name", "description"])
    args = parser.parse_args()
    
    generate_crud(args.domain, args.fields)
```

**Uso:**
```bash
python scripts/generate_crud.py users --fields name email role
```

### 13.3. Generadores de Modelos

```python
# scripts/generate_models.py
from sqlalchemy import Column, String, Integer, create_engine
from sqlalchemy.ext.declarative import declarative_base

def generate_sqlalchemy_models(csv_file: str):
    """Generar modelos SQLAlchemy desde CSV."""
    import csv
    
    Base = declarative_base()
    
    with open(csv_file) as f:
        reader = csv.DictReader(f)
        for row in reader:
            model_name = row["model"]
            fields = row["fields"].split(",")
            
            # Dinámicamente crear clase
            attrs = {"__tablename__": model_name.lower()}
            attrs["id"] = Column(String(36), primary_key=True)
            
            for field in fields:
                attrs[field] = Column(String(255))
            
            model_class = type(model_name, (Base,), attrs)
```

### 13.4. CLI Interna

```python
# scripts/cli.py
import typer
from typing import List

app = typer.Typer()

@app.command()
def init_project(name: str, domain: str = "items"):
    """Inicializar nuevo servicio."""
    # Crear estructura
    print(f"Initializing {name}...")

@app.command()
def generate_crud(domain: str, fields: List[str]):
    """Generar CRUD."""
    print(f"Generating CRUD for {domain}...")

@app.command()
def run_migrations(env: str = "dev"):
    """Ejecutar migraciones."""
    print(f"Running migrations for {env}...")

if __name__ == "__main__":
    app()
```

**Uso:**
```bash
python scripts/cli.py init-project --name my-service --domain emails
python scripts/cli.py generate-crud --domain users --fields name email role
python scripts/cli.py run-migrations --env prod
```

---

## 14. Guías de Buenas Prácticas

### 14.1. Manejo de Errores

**Jerarquía de excepciones:**
```python
class DomainError(Exception):
    """Base para excepciones de dominio."""
    pass

class ValidationError(DomainError):
    """Validación de entrada fallida."""
    pass

class InvalidEmail(ValidationError):
    """Email inválido."""
    pass

class BusinessRuleViolation(DomainError):
    """Violación de regla de negocio."""
    pass

class RateLimitExceeded(BusinessRuleViolation):
    """Límite de rate excedido."""
    pass

class InfrastructureError(Exception):
    """Error de infraestructura."""
    pass

class DatabaseError(InfrastructureError):
    """Error de BD."""
    pass

class ExternalServiceError(InfrastructureError):
    """Error de servicio externo."""
    pass
```

**Manejo en router:**
```python
try:
    result = await service.send(mail)
    return MailResponse.from_domain(result)

except InvalidEmail as e:
    raise HTTPException(status_code=400, detail=str(e))

except RateLimitExceeded as e:
    raise HTTPException(status_code=429, detail="Too many requests")

except DatabaseError as e:
    logger.error(f"Database error", exc_info=True)
    raise HTTPException(status_code=500, detail="Internal server error")

except ExternalServiceError as e:
    logger.warning(f"External service unavailable: {e}")
    raise HTTPException(status_code=503, detail="Service temporarily unavailable")

except Exception as e:
    logger.exception(f"Unexpected error")
    raise HTTPException(status_code=500)
```

### 14.2. Convenciones de Nombres

**Variables y funciones:** snake_case
```python
user_email = "user@example.com"
is_email_valid = True

def send_email_notification():
    pass
```

**Clases:** PascalCase
```python
class MailService:
    pass

class InvalidEmailError(Exception):
    pass
```

**Constantes:** UPPER_SNAKE_CASE
```python
MAX_EMAILS_PER_MINUTE = 100
DEFAULT_TIMEOUT_SECONDS = 30
BLOCKED_DOMAINS = ["spam.com"]
```

**Privadas:** _leading_underscore
```python
class MailService:
    def _validate_email(self, email: str) -> bool:
        """Método privado."""
        pass
```

### 14.3. Optimización

**Query optimization:**
```python
# ❌ N+1 queries
users = await session.execute(select(User))
for user in users:
    emails = await session.execute(select(Mail).where(Mail.user_id == user.id))

# ✅ Eager loading
users = await session.execute(
    select(User).options(selectinload(User.emails))
)
```

**Índices en BD:**
```python
class MailORM(Base):
    __tablename__ = "mails"
    
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    to: Mapped[str] = mapped_column(String(255), index=True)  # Índice
    status: Mapped[str] = mapped_column(String(20), index=True)  # Índice
    created_at: Mapped[datetime] = mapped_column(DateTime, index=True)  # Índice
```

### 14.4. Patrones y Antipatrones

**Patrón: Service Locator (bad)**
```python
# ❌ ANTI-PATTERN: Global service locator
class ServiceLocator:
    _services = {}
    
    @classmethod
    def get(cls, service_name: str):
        return cls._services.get(service_name)

# Difícil de testear, acoplamiento global
repo = ServiceLocator.get("mail_repository")
```

**Patrón: Dependency Injection (good)**
```python
# ✅ PATTERN: Dependency Injection
def get_mail_service(
    repo: MailRepository = Depends(get_mail_repository),
) -> MailService:
    return MailService(repo=repo)

# Fácil de testear, inyectar mocks
```

**Antipatrón: God Objects**
```python
# ❌ ANTI-PATTERN: Una clase con todo
class MailManager:
    def send_email(self): pass
    def validate_email(self): pass
    def get_email_quota(self): pass
    def log_email(self): pass
    def track_metrics(self): pass
    # ... 50 métodos más

# ✅ PATTERN: Single Responsibility
class MailService:
    def send(self, mail: Mail): pass

class EmailValidator:
    def validate(self, email: str): bool

class QuotaManager:
    def get_quota(self, user_id: str): int
```

---

## 15. Ejemplos de Implementación

### 15.1. Proyecto Minimal

```
minimal-service/
├── src/
│   ├── main.py              # FastAPI app
│   ├── config.py            # Configuración
│   ├── items/               # Un solo dominio
│   │   ├── router.py
│   │   ├── schemas.py       # ItemCreate, ItemResponse
│   │   ├── service.py       # crear, listar, obtener
│   │   ├── repository.py    # Contrato
│   │   └── dependencies.py
│   └── repository/
│       └── memory/
│           └── items_repository.py
│
├── test/
│   └── test_items.py
│
├── pyproject.toml
├── docker-compose.yml
└── README.md
```

**Implementación mínima:**
```python
# src/main.py
from fastapi import FastAPI
from src.items.router import router

app = FastAPI(title="Minimal Service")
app.include_router(router)

# src/items/router.py
@router.get("/items/{item_id}")
async def get_item(item_id: str, service = Depends(get_item_service)):
    return await service.get(item_id)
```

### 15.2. Proyecto Avanzado

Igual al repsoitorio genesys-service con:
- Múltiples dominios (mail, identity).
- Workers asíncronos.
- Múltiples adaptadores.
- Observabilité completa.

### 15.3. Integraciones Comunes

**Con PostgreSQL:**
```python
DATABASE_URL = "postgresql+asyncpg://user:pass@localhost/dbname"
engine = create_async_engine(DATABASE_URL)
```

**Con Redis:**
```python
redis = aioredis.from_url("redis://localhost:6379")
```

**Con Genesys:**
```python
class MailGenesysRepository(MailRepository):
    def __init__(self, api_key: str):
        self.client = GenesysClient(api_key)
    
    async def send(self, mail: Mail):
        response = await self.client.send_email(mail)
        return mail.with_status(MailStatus.SENT)
```

---

## 16. Anexos

### 16.1. Cheatsheet de Arquitectura

```
┌─── FastAPI Router ────────────────────┐
│  @router.post("/send")                │
│  Validar, orquestar, mapear           │
└───────────────────────────────────────┘
            ↓
┌─── Service (Dominio) ─────────────────┐
│  async def send(mail: Mail)           │
│  Lógica, validaciones complejas       │
└───────────────────────────────────────┘
            ↓
┌─── Repository (Contrato) ─────────────┐
│  async def send(mail: Mail)           │
│  Interface, no implementación         │
└───────────────────────────────────────┘
            ↓
┌─── Adapter (Infraestructura) ─────────┐
│  class MailGenesysRepository          │
│  Implementación concreta              │
└───────────────────────────────────────┘
```

**Inyección:**
```python
@router.post("/send")
async def send_mail(
    mail: MailCreate,
    service: MailService = Depends(get_mail_service),  # ← Inyección
) -> MailResponse:
    result = await service.send(mail)
    return MailResponse.from_domain(result)
```

### 16.2. Diagramas de Secuencia

**Flujo de envío de email:**
```
Cliente          API          Service       Repository     Genesys
  │               │              │               │            │
  ├──POST /send───→│              │               │            │
  │                ├─validate─────→              │            │
  │                │    ✓         │               │            │
  │                ├─call send────→              │            │
  │                │               ├─send────────→            │
  │                │               │               ├─API call──→
  │                │               │               │←─✓response─┤
  │                │               │←──return─────┤
  │                │←──return──────┤               │            │
  │←──201 Created──┤               │               │            │
  │                │               │               │            │
```

### 16.3. Plantillas de Documentación

**Para cada dominio:**
```markdown
# Dominio: Mail

## Responsabilidades
- Enviar emails
- Gestionar estado de emails

## APIs
- POST /v1/mail/send
- GET /v1/mail/{id}
- GET /v1/mail (con paginación)

## Errores
- 400 InvalidEmail
- 429 RateLimitExceeded

## Dependencias
- Genesys API

## Métricas
- emails_sent_total
- email_processing_seconds
```

### 16.4. Estándares de Commits

**Conventional Commits:**
```
feat(mail): Add email scheduling functionality
^    ^     ^
|    |     └─ Description
|    └────── Scope
└─────────── Type (feat, fix, docs, style, refactor, test, chore)

Body (optional):
- Explain what and why, not how
- Reference issues: Fixes #123

Footer (optional):
BREAKING CHANGE: description
```

**Ejemplos:**
```bash
git commit -m "feat(mail): Add email scheduling with cron jobs"
git commit -m "fix(identities): Fix token refresh race condition"
git commit -m "docs(api): Update OpenAPI examples"
git commit -m "test(mail): Add integration tests for Genesys adapter"
git commit -m "refactor(service): Extract validation logic to separate class"
```

---

## Conclusión

Este framework proporciona un fundamento sólido y escalable para desarrollar servicios REST empresariales.
Adhiriendo a estos principios, patrones y prácticas, los equipos pueden:

- Reducir el time-to-market de nuevas funcionalidades.
- Minimizar el riesgo operacional y de seguridad.
- Mantener código limpio, testeable y mantenible.
- Colaborar efectivamente entre múltiples equipos.
- Escalar la organización sin pérdida de calidad.

Recuerda: la arquitectura no es el objetive final, sino el medio para habilitar los objetivos del negocio.
