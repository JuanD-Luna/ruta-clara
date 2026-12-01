# Arquitectura

Aplicación local de tres piezas: servidor HTTP de Python estándar, interfaz HTML/CSS/JavaScript y base relacional SQLite. El navegador usa rutas JSON del mismo origen. `server.py` gestiona autenticación, autorización, validación básica y persistencia; `public/` contiene vistas responsive.

La configuración enlaza a `127.0.0.1`, no es un despliegue comercial. SQLite funciona para la demostración individual; concurrencia y alta disponibilidad requieren otra plataforma. No se configuró TLS, recuperación de contraseña, monitoreo ni despliegue remoto.

La sesión usa cookie HttpOnly y SameSite=Strict firmada con HMAC. Las contraseñas se derivan con PBKDF2-HMAC-SHA256. Las rutas verifican el rol; el conductor solo consulta sus órdenes asignadas y solo puede iniciar o completar esos servicios.

El frontend incluye resumen, órdenes, catálogos, creación, filtros, asignación, detalle y cambios de estado. CSS adapta la navegación y las tarjetas a pantallas angostas. No se afirma certificación WCAG ni validación de usabilidad con usuarios: requieren evaluación específica.
