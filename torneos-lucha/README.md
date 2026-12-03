# Servicio REST de torneos de lucha

Servicio REST independiente para gestionar torneos de jiu jitsu y judo.
Incluye entidades de dominio, reglas de elegibilidad, persistencia SQLite,
endpoints de registro, inicio de sesión, torneos, inscripciones y cruces.
La interfaz web se sirve desde `/`.

## Ejecutar

```powershell
python -m pip install -e ".[dev]"
$env:PYTHONPATH = "src"
uvicorn torneos_lucha_api.main:app --reload
```

La interfaz web está disponible en `/` y la documentación OpenAPI en `/docs`.
El endpoint `/status/health` solo comprueba que la API está activa.

## Probar

```powershell
python -m pytest
```

## Capas

- `torneos_lucha_api.torneos.router`: contratos HTTP.
- `torneos_lucha_api.torneos.services`: casos de uso separados por área.
- `torneos_lucha_api.torneos.repository`: puertos estrechos por caso de uso.
- `torneos_lucha_api.torneos.sqlite_repository`: persistencia SQLite.
- `torneos_lucha_api.static`: interfaz web adaptable a móviles.
- `torneos_lucha_api.main`: composición de la aplicación y mapeo de error.

Los servicios dependen solo de los métodos definidos en sus protocolos.
`SQLiteTournamentRepository` implementa esos puertos y ejecuta el acceso
bloqueante fuera del event loop. Dirección: API → servicios → puertos ← SQLite.

## Pendiente de definición

- Integrar autenticación real mediante tokens y autorización por roles.
- Definir el comportamiento exacto de los límites compartidos de peso.
- Conservar y auditar operaciones administrativas.

Las reglas implementadas y sus decisiones se describen en
[`docs/API/torneos.md`](docs/API/torneos.md).
