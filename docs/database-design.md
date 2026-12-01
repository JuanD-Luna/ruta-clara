# Diseño de base de datos

## Entidades y relaciones

```mermaid
erDiagram
  USERS ||--o| DRIVERS : identifica
  DRIVERS ||--o{ SERVICES : conduce
  VEHICLES ||--o{ SERVICES : asignado
  FARMS ||--o{ SERVICES : origen
  PLANTS ||--o{ SERVICES : destino
  SERVICES {
    int id PK
    string order_no UK
    string remission
    date service_date
    int farm_id FK
    int plant_id FK
    int driver_id FK
    int vehicle_id FK
    int crates
    int birds_per_crate
    string status
  }
```

## Tablas y claves

- `users`: `id` PK, nombre, email único, clave derivada, rol (admin/driver), activo.
- `drivers`: `id` PK, `user_id` FK única opcional, nombre, teléfono, activo.
- `vehicles`: `id` PK, placa única, descripción, activo.
- `farms`: `id` PK, nombre único, ubicación, activo.
- `plants`: `id` PK, nombre único, ubicación, activo.
- `services`: `id` PK, `order_no` único, remisión, fecha, granja/planta/conductor/vehículo FK, cliente, tarifa opcional, galpón, sexo, huacales y aves por huacal positivos, candado, turno/fecha, turnos de cargue y sacrificio, notas, estado y marcas de tiempo.

Índices por fecha y conductor/estado. Los catálogos se enlazan por claves, no se duplican como texto en la orden.

## Decisiones pendientes

`remission` se incluye por la propuesta de Fase 2 aunque no se distingue en las imágenes. No se separa empresa cliente ni firma digital. La tarifa es opcional según el contexto de Fase 2; moneda, unidad y regla por granja/cliente necesitan confirmación. Se conservan los términos de turnos y galpón sin atribuirles semántica adicional.
