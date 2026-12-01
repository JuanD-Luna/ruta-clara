# Requisitos

| ID | Rol | Requisito | Prioridad | Criterio de aceptación |
|---|---|---|---|---|
| RF-01 | Ambos | Iniciar sesión individual | Alta | Datos válidos abren sesión; datos inválidos muestran error general |
| RF-02 | Administrador | Ver resumen y servicios | Alta | Tablero cuenta datos persistidos |
| RF-03 | Administrador | Crear, editar, consultar y desactivar conductores, vehículos, granjas y plantas | Alta | Campos requeridos se validan y guardan |
| RF-04 | Administrador | Crear orden de transporte | Alta | Orden única con fecha, granja, planta y huacales positivos |
| RF-05 | Administrador | Asignar conductor y vehículo | Alta | Asignación persistida y disponible para el conductor |
| RF-06 | Ambos | Consultar servicios y detalles | Alta | Conductor solo accede a órdenes propias |
| RF-07 | Conductor | Cambiar estado | Alta | Solo conductor asignado puede iniciar/completar su servicio |
| RF-08 | Administrador | Buscar y consultar historial | Media | Puede ver todos los servicios y filtrar por texto/estado |
| RF-09 | Administrador | Filtrar por fecha, conductor, vehículo, granja, destino y estado | Media | Cada criterio puede aplicarse y combinarse sin ocultar registros válidos |
| RF-10 | Administrador | Editar y cancelar servicios existentes | Media | Cambios validados se conservan en historial con estado correspondiente |
| RNF-01 | Ambos | Interfaz adaptable | Alta | Layout se ajusta a móvil y escritorio |
| RNF-02 | Sistema | Seguridad básica por rol | Alta | Rutas protegidas; contraseña derivada con PBKDF2 |
| RNF-03 | Sistema | Integridad | Alta | FK, orden única, cantidades positivas en SQLite |
| RNF-04 | Ambos | Usabilidad | Media | Formularios claros y errores en español |
| RNF-05 | Sistema | Mantenibilidad | Media | Código separado por servidor, UI y documentación |
| RNF-06 | Sistema | Privacidad | Alta | Solo datos ficticios en demo; servidor enlaza a localhost |

## Fuera de alcance

GPS, contabilidad, nómina, optimización de rutas y despliegue multiusuario en internet. La remisión procede de Fase 2, pero no se identifica claramente en las fotos. Los turnos deben confirmarse.
