# Pruebas y validación

Suite ejecutada el 11 de noviembre de 2026 con Python `unittest` y una base SQLite temporal por prueba. Resultado final: **4 pruebas aprobadas, 0 fallidas** (`python -m unittest discover -s tests -v`). La primera ejecución detectó conexiones SQLite que impedían borrar las bases temporales en Windows y una comprobación de texto sensible a mayúsculas; se cerraron conexiones al finalizar cada uso y se ajustó la aserción. El segundo ciclo pasó completo.

| ID | Requisito | Descripción | Esperado | Resultado observado | Estado | Corrección |
|---|---|---|---|---|---|---|
| TU-01 | RNF-02 | Derivación y verificación de contraseñas | Clave almacenada no es texto plano; correcta acepta e incorrecta rechaza | Coincide | Aprobada | Ninguna |
| TI-01 | RF-04/05/06/07 | Admin crea servicio asignado; conductor consulta e inicia/completa; admin verifica | Cambios persisten y se ven entre roles | Flujo completo; HTTP 201/200 | Aprobada | Ninguna |
| TI-02 | RNF-02/RF-07 | Otro conductor intenta cambiar estado | Acceso denegado | HTTP 403 | Aprobada | Ninguna |
| TU-02 | RF-04/RNF-03 | Crear servicio con huacales en cero | HTTP 400 y mensaje de validación | Rechazo claro en español | Aprobada | Se agregó validación explícita antes de insertar |
| TI-03 | RF-03 | Crear, editar y desactivar vehículo de prueba | Cambios se guardan y el registro inactivo deja de aparecer | HTTP 201/200/200; no aparece en lista activa | Aprobada | Baja lógica recuperable por base de datos |

Las pruebas cubren API y reglas esenciales. Se revisó manualmente en el navegador local el acceso administrativo, el alta de una orden ficticia, la consulta desde el perfil conductor y el inicio del servicio. No se ejecutó prueba automatizada de navegador, carga, seguridad externa, accesibilidad ni prueba de usabilidad con personas. No se publican resultados para esas actividades.

## Validación funcional pendiente

| Requisito | Estado |
|---|---|
| Inicio de sesión por rol | Implementado y probado |
| Datos maestros: alta y consulta | Implementado; edición/baja no disponible |
| Crear, consultar y asignar orden | Implementado y probado |
| Filtro por texto/estado | Implementado en interfaz; cobertura automatizada pendiente |
| Filtros por fecha, conductor, vehículo, granja y destino | Pendiente |
| Edición/cancelación de órdenes | Pendiente |
| Conductor consulta asignación y actualiza estado | Implementado y probado |
| Historial administrativo | Consulta disponible |
| Edición/cancelación de órdenes | Pendiente |
| Pruebas de interfaz móvil, capturas y validación con usuarios | Pendiente de evidencia visual/usuario |
