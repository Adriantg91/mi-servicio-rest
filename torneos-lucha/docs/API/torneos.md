# Contrato de torneos

## Alcance

Servicio para eventos de jiu jitsu y judo. Las rutas bajo `/v1` implementan
los casos de uso solicitados con persistencia SQLite local.

| Método | Ruta | Caso de uso |
| --- | --- | --- |
| `POST` | `/v1/users` | Registro de usuario |
| `POST` | `/v1/sessions` | Inicio de sesión |
| `GET` | `/v1/tournaments` | Consulta de torneos disponibles |
| `POST` | `/v1/tournaments/{tournament_id}/registrations` | Inscripción |
| `POST` | `/v1/admin/tournaments` | Creación de torneo |
| `POST` | `/v1/admin/tournaments/{tournament_id}/referees` | Asignación de árbitro al torneo |
| `POST` | `/v1/admin/tournaments/{tournament_id}/pairings/enable` | Habilitación de cruces |
| `POST` | `/v1/admin/matches/{match_id}/referee` | Asignación de árbitro al combate |

Las rutas `/admin` usan roles de la aplicación, pero todavía requieren
autenticación real antes de desplegarse en producción.

## Requisitos aportados

- Roles indicados: `admin`, `luchador` y `arbitro`.
- Cinturones indicados: blanco, azul, morado, marrón y negro.
- Edades: junior de 14 a 17, senior de 18 a 29, master de 30 a 35 y master1
  de 36 a 40. Después continúan de cinco en cinco hasta 80 años.
- Pesos indicados: 66–71 kg, 72–77 kg, 77–82 kg, 83–86 kg, 87–92 kg,
  92–96 kg y más de 100 kg.
- Un luchador puede competir en una categoría de edad inferior y no en una
  superior. Se indicó aplicar la misma regla al peso.
- Los campeonatos tienen importe decimal y moneda ISO de tres letras.

## Reglas implementadas

- Las edades compartidas se resuelven sin solapamiento: master1 usa 36–40 y
  las categorías posteriores van de 41–45 hasta 76–80.
- Los rangos de peso conservan los límites indicados y mantienen abierto el
  rango superior desde más de 100 kg.
- Un luchador puede inscribirse en categorías iguales o inferiores a su edad
  y peso; no puede inscribirse en categorías superiores.
- Los cruces requieren misma disciplina, categoría de edad y categoría de peso.
- La asignación de árbitros a torneos y combates exige el rol `arbitro`.
