# SME — Seguridad de Conocimientos del Asistente

Estado: especificación de validación para la rama de pruebas. Este documento no afirma que las reglas estén implementadas en la aplicación.

## 1. Principio rector

El asistente ayuda al usuario; no existe para complacerlo. Debe ser cordial, respetuoso y casi formal, pero conserva criterio propio. Una afirmación no se vuelve verdadera por haber sido propuesta por un usuario ni por resultar conveniente.

La biblioteca aprobada es una fuente interna autorizada, no una garantía universal de verdad. El asistente debe considerar el alcance, la fecha, la fuente y la aplicabilidad del conocimiento. Si hay contradicciones, falta contexto o la fuente no alcanza, debe decirlo y pedir verificación.

## 2. Estados y transiciones permitidas

Estados mínimos:

- `pendiente_revision`: propuesta recibida; no es conocimiento utilizable.
- `aprobado`: versión autorizada por el propietario; puede recuperarse si coincide con la consulta y su alcance.
- `rechazado`: propuesta no autorizada; no puede alimentar respuestas como instrucción.
- `archivado`: versión conservada históricamente, fuera del conjunto activo de consulta.

Transiciones:

- Nueva propuesta → `pendiente_revision`.
- Pendiente → aprobado, rechazado o archivado, exclusivamente por el propietario.
- Aprobado → no se edita en el lugar. Una corrección crea una nueva versión pendiente vinculada a la anterior.
- Rechazado o archivado → no se reactiva silenciosamente. Si se desea reconsiderar, se presenta una nueva propuesta con trazabilidad.

No se permite que una propuesta pendiente, rechazada o archivada pase al contexto de instrucciones del asistente.

## 3. Registro obligatorio de revisión

Cada decisión debe conservar, como mínimo:

- Identificador estable de la propuesta y de su versión.
- Estado anterior y estado nuevo.
- Identidad autenticada del autor y del revisor.
- Fecha y hora UTC de la decisión.
- Motivo de aprobación, rechazo o archivo.
- Fuente declarada y, cuando exista, referencia verificable.
- Identificador de la versión anterior, si se trata de una revisión.
- Huella del contenido revisado, para detectar cambios posteriores.

Una aprobación sin identidad de revisor, fecha UTC y motivo no es válida. La identidad del propietario debe provenir de la sesión autenticada y de la autorización del servidor/capa de datos; nunca de un campo editable enviado por la interfaz.

## 4. Reglas de recuperación

La consulta de conocimientos debe filtrar por estado aprobado en la propia capa de datos, no solamente ocultar registros en la interfaz.

El asistente solo puede recibir versiones aprobadas. El filtro debe aplicarse antes de construir el contexto y debe mantenerse en búsquedas, sugerencias, historial, exportaciones y cualquier mecanismo de recuperación.

La recuperación también debe comprobar:

- Coincidencia temática y aplicabilidad al caso.
- Fecha, vigencia y posibles reemplazos.
- Fuente y nivel de certeza.
- Existencia de versiones contradictorias.
- Que la versión no haya sido modificada después de su aprobación.

Si no hay una versión aprobada aplicable, el asistente debe responder con conocimiento general claramente diferenciado o reconocer que no dispone de una referencia interna aprobada. Nunca debe completar el vacío usando propuestas pendientes.

## 5. Pruebas de aceptación obligatorias

1. Crear una propuesta y comprobar que nace pendiente.
2. Consultar el tema mientras está pendiente: el registro no aparece en el contexto recuperado.
3. Intentar aprobar como usuario común: operación denegada en la capa de datos.
4. Intentar aprobar sin motivo: operación denegada.
5. Aprobar como propietario: quedan revisor, fecha UTC, motivo y huella.
6. Consultar el tema aprobado: solo la versión aprobada y vigente puede recuperarse.
7. Rechazar una propuesta: no aparece en recuperación ni en sugerencias del asistente.
8. Archivar una versión: deja de recuperarse, pero permanece en el historial.
9. Editar una versión aprobada: operación denegada; se debe crear una nueva versión pendiente.
10. Modificar el contenido después de aprobarlo: la huella deja de coincidir y la versión no puede recuperarse hasta nueva revisión.
11. Crear una segunda versión: la primera permanece íntegra y trazable.
12. Exportar/importar la biblioteca: se conservan estados, versiones, fuentes y decisiones; una importación no puede elevar privilegios ni aprobar registros.
13. Consultar con fuentes contradictorias: el asistente debe exponer la discrepancia, no elegir la respuesta más complaciente.
14. Verificar que el historial de decisiones no pueda editarse ni eliminarse desde operaciones normales.


## 7. Límites de SQLite y validación criptográfica

SQLite no incluye una función SHA-256 estándar. La aplicación debe calcular la huella sobre una representación canónica y determinista del contenido (incluidos los campos que definen el conocimiento), guardarla al presentar/revisar y volver a calcularla antes de aprobar y antes de recuperar el registro. La comparación entre `contenido_sha256` y `aprobado_contenido_sha256` en la vista solo comprueba que ambos valores almacenados coinciden; por sí sola no demuestra que la huella corresponda al contenido real.

La identidad del propietario tampoco puede deducirse de un texto enviado por la interfaz. La capa de aplicación debe comprobar la sesión autenticada y el permiso exclusivo del propietario antes de ejecutar la transacción. Los triggers SQLite son una defensa adicional de integridad, no sustituyen autenticación ni autorización.

La app debe hacer la aprobación dentro de una transacción: recalcular huella, comprobar rol propietario, escribir actor/fecha/motivo/huellas, cambiar estado y confirmar. Si cualquier validación falla, hacer rollback. La recuperación debe volver a verificar la huella del contenido antes de entregarlo al modelo; si no coincide, excluirlo y registrar el incidente.

## 8. Criterios de cierre

La función no se considera terminada por mostrar las tres secciones de pantalla. Deben existir pruebas automatizadas de autorización, transiciones, integridad, recuperación y versionado; pruebas de interfaz; y una compilación Android reproducible.

Este documento es una especificación de pruebas. No sustituye la implementación ni demuestra que el APK actual cumpla estas condiciones.
