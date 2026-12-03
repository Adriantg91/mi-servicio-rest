# ADR 001: estructura hexagonal

## Estado

Aceptada para el scaffold.

## Contexto

El servicio debe poder recibir adaptadores de persistencia y autenticación
sin acoplar la API ni los casos de uso a proveedores concretos.

## Decisión

Las rutas HTTP dependen de servicios de aplicación. Los servicios dependerán
de contratos de repositorio; sus adaptadores concretos se incorporarán cuando
se definan persistencia e integración.

## Consecuencias

- Las rutas y los casos de uso pueden probarse sin una base de datos.
- El scaffold devuelve `501` en los casos de uso aún no implementados.
- No se declara proveedor de persistencia ni mecanismo de autenticación.
