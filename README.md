# Ruta Clara

MVP académico para registrar y consultar órdenes de transporte de pollo en pie entre granjas y plantas. La interfaz es adaptable a computador y teléfono; el servidor usa Python estándar y SQLite, sin paquetes de terceros.

## Requisitos y ejecución

- Python 3.9 o posterior.
- Desde PowerShell, en la carpeta del proyecto, define las claves locales antes del primer inicio:

```powershell
$env:DEMO_ADMIN_PASSWORD = Read-Host "Clave local para administración"
$env:DEMO_DRIVER_PASSWORD = Read-Host "Clave local para conductor"
python server.py
```

Abre `http://127.0.0.1:8000`. Los correos locales son `admin@demo.local` y `conductor@demo.local`; las claves son las que se ingresaron en PowerShell. La primera ejecución crea una base nueva en `data/transport.db`. La aplicación no carga archivos `.env` automáticamente. Si necesitas mantener las sesiones al reiniciar el servidor, configura `APP_SECRET` con un secreto aleatorio propio; si no, la clave de sesión se genera nuevamente en cada ejecución.

La base de datos local y los archivos de entorno están excluidos de Git. No reutilices datos o claves de demostración en un servidor público. El prototipo escucha en `localhost` y no incluye TLS, despliegue compartido, monitoreo ni recuperación de cuenta.

## Funciones

- Inicio de sesión por perfil de administrador o conductor.
- Administración de catálogos de conductores, vehículos, granjas y plantas.
- Creación, asignación, consulta y seguimiento de órdenes.
- Actualización de estado por el conductor asignado y consulta del historial.
- Cálculo de aves estimadas como huacales por aves por huacal.

## Pruebas

Ejecuta la suite automatizada con `python -m unittest discover -s tests -v`.

## Estructura

- `server.py`: servidor HTTP, autenticación, autorización, validación y persistencia.
- `public/`: interfaz HTML, CSS y JavaScript.
- `data/`: base SQLite local creada al iniciar (no se publica).
- `tests/`: pruebas automatizadas de reglas y flujos.
- `docs/`: requisitos, arquitectura, diseño, decisiones, pruebas, diagrama y capturas de demostración.

## Diagrama y capturas

El diagrama detallado del flujo está en [`docs/diagrams.md`](docs/diagrams.md) y como imagen en [`docs/screenshots/flujo_aplicacion.png`](docs/screenshots/flujo_aplicacion.png). Las capturas de la interfaz usan registros ficticios y están en [`docs/screenshots/`](docs/screenshots/).

Las funciones de GPS, contabilidad y optimización de rutas quedan fuera del MVP. Los filtros avanzados, la edición o cancelación de órdenes y la evaluación de usabilidad con participantes requieren trabajo adicional.
