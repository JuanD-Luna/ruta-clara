# Diagramas de análisis

## Casos de uso

```mermaid
flowchart LR
  A[Administrador] --> L((Iniciar sesión))
  A --> M((Gestionar datos maestros))
  A --> C((Crear orden))
  A --> X((Asignar conductor y vehículo))
  A --> H((Consultar historial))
  D[Conductor] --> L
  D --> Q((Consultar órdenes asignadas))
  D --> S((Actualizar estado))
```

## Clases

```mermaid
classDiagram
 class User {+id +name +email +role +active}
 class Driver {+id +user_id +name +phone +active}
 class Vehicle {+id +plate +description +active}
 class Farm {+id +name +location +active}
 class Plant {+id +name +location +active}
 class Service {+id +order_no +remission +service_date +crates +birds_per_crate +status}
 User "1" --> "0..1" Driver
 Driver "0..1" --> "0..*" Service
 Vehicle "0..1" --> "0..*" Service
 Farm "1" --> "0..*" Service : origen
 Plant "1" --> "0..*" Service : destino
```

## Flujo completo de la aplicación

```mermaid
flowchart TD
    A[Administrador inicia sesión] --> B[Servidor valida credenciales y rol]
    B --> C[Administra granjas, plantas, conductores y vehículos]
    C --> D[Crea orden con fecha, origen, destino y cantidades]
    D --> E{¿Campos válidos y cantidades positivas?}
    E -- No --> F[Interfaz presenta error y permite corregir]
    F --> D
    E -- Sí --> G[Asigna conductor y vehículo]
    G --> H[Servidor valida permisos y guarda en SQLite]
    H --> I[La orden queda asignada]
    I --> J[Conductor inicia sesión]
    J --> K[Servidor filtra y entrega solo sus órdenes]
    K --> L[Conductor consulta el detalle]
    L --> M[Inicia el servicio: En curso]
    M --> N[Finaliza el servicio: Completado]
    N --> O[Administrador consulta estado e historial]
```

![Flujo completo de Ruta Clara](screenshots/flujo_aplicacion.png)

La interfaz del navegador envía solicitudes al servidor HTTP de Python. El servidor comprueba la sesión y el rol, valida las operaciones y guarda los registros en SQLite. La base de datos y el servidor se ejecutan localmente.

## Capturas de demostración

Las cuatro imágenes incorporadas se extrajeron del informe de Fase 3 y se recortaron para mostrar la aplicación sin la barra del navegador. Los registros visibles son de demostración; no se incorporaron números de identificación ni datos personales observados en las órdenes impresas.

- [Acceso](screenshots/01_acceso.png)
- [Panel administrativo](screenshots/02_panel_administrativo.png)
- [Servicios del administrador](screenshots/03_servicios_administrador.png)
- [Servicios asignados al conductor](screenshots/04_servicios_conductor.png)
