# SME — Arquitectura del asistente inteligente

Estado: diseño técnico para evolucionar el asistente operativo existente. No afirma que un modelo de IA ya esté conectado.

## 1. Punto de partida verificado

En la rama de pruebas, el asistente actual vive en `index.html` y contiene, entre otras, estas funciones:

- `smeAssistantReply(raw)`: enrutador determinístico de frases y palabras clave.
- `smeAssistantStatus()`: resume órdenes, presupuestos, tareas, repuestos, agenda y avisos sujetos a permisos.
- `smeAssistantRelevantKnowledge(raw)`: recupera conocimiento aprobado por coincidencia de palabras.
- `smeAssistantNavigate(key, action)`: abre módulos después de comprobar permisos.
- `smeAssistantPrepareBudgetDraft(raw)`: prepara un borrador sin guardar automáticamente.
- `smeAssistantSafetyReview(query)`: aplica controles básicos de seguridad.

La interfaz y varias acciones operativas ya existen. El límite actual es que una consulta desconocida termina en una respuesta fija: no existe todavía un adaptador de modelo generativo ni un servicio de razonamiento conectado.

## 2. Objetivo de arquitectura

Mantener un solo asistente y separar responsabilidades:

1. Interfaz conversacional: mensajes, sugerencias, voz y contexto visual.
2. Orquestador: entiende intención, decide qué contexto necesita y coordina herramientas.
3. Proveedor de razonamiento: modelo generativo opcional, sustituible y desacoplado del resto.
4. Recuperación: conocimientos aprobados, historial pertinente y datos autorizados de SME.
5. Herramientas: consultas y acciones explícitas de los módulos SME.
6. Política y permisos: límites de seguridad, autorización y confirmación.
7. Registro: auditoría de acciones y resultados, sin guardar secretos ni enviar datos innecesarios.

## 3. Arquitectura híbrida sin dependencia obligatoria

- Modo local: disponible sin Internet. Conserva navegación, consultas locales, resúmenes, reglas de seguridad y respuestas determinísticas existentes.
- Modo conectado: si hay proveedor configurado y conectividad, se puede solicitar razonamiento generativo para consultas abiertas.
- Si el proveedor falla, no responde o no está configurado, volver al modo local sin bloquear la aplicación.
- No se requiere una suscripción mensual para que la aplicación abra ni para usar sus funciones locales.
- No incluir claves privadas de API en `index.html`, APK, almacenamiento local ni repositorio. Un proveedor remoto requiere un intermediario seguro con credenciales fuera del cliente. Si no existe ese intermediario, la integración remota queda deshabilitada.
- Un modelo local descargable puede estudiarse como proveedor alternativo, sujeto a memoria, almacenamiento, velocidad y compatibilidad del dispositivo.

## 4. Contrato interno del motor

El orquestador debe recibir un objeto de entrada con:

- texto del usuario;
- usuario autenticado y permisos efectivos, obtenidos desde el estado de sesión, nunca desde el texto;
- página y contexto de trabajo actual;
- historial conversacional acotado;
- conectividad y proveedor disponible.

Debe producir una respuesta estructurada:

- `message`: respuesta legible;
- `intent`: intención identificada y nivel de confianza;
- `needs_clarification`: si falta un dato esencial;
- `tool_proposals`: propuestas tipadas, nunca ejecutadas implícitamente;
- `sources`: registros o conocimientos usados;
- `risk_level`: normal, advertencia o crítico;
- `requires_confirmation`: si la acción cambia datos o tiene consecuencias;
- `fallback_reason`: por qué se usó modo local, si corresponde.

El modelo no recibe acceso directo a SQLite ni puede ejecutar SQL. Solo puede solicitar herramientas tipadas que el orquestador valida contra permisos y esquemas.

## 5. Ciclo de razonamiento

1. Clasificar la solicitud: conversación, consulta, diagnóstico, planificación, búsqueda o acción.
2. Detectar datos faltantes y preguntar solo lo esencial.
3. Recuperar únicamente datos visibles para el usuario y conocimientos aprobados aplicables.
4. Preparar contexto mínimo, con identificadores internos necesarios y sin datos personales superfluos.
5. Analizar alternativas, incertidumbre y contradicciones.
6. Formular respuesta con hechos, hipótesis y recomendaciones diferenciados.
7. Si propone una acción, validar permisos otra vez en el momento de ejecutarla.
8. Mostrar resumen y pedir confirmación para cambios.
9. Ejecutar la herramienta local y comprobar su resultado.
10. Informar qué se hizo y qué quedó pendiente; nunca afirmar éxito antes de recibir confirmación de la herramienta.

## 6. Reglas de conducta del asistente

- Ayuda al usuario; no busca complacerlo.
- Tono cordial, carismático, respetuoso y casi formal; criterio firme.
- No inventa datos, diagnósticos, precios, disponibilidad, resultados ni acciones.
- Expone incertidumbre y pide mediciones o antecedentes cuando sean necesarios.
- Distingue hechos registrados, conocimientos aprobados, hipótesis y conocimiento general del modelo.
- No presenta una propuesta pendiente o rechazada como conocimiento autorizado.
- Puede discrepar con el usuario y explicar por qué, sin ser agresivo.
- No sustituye inspecciones mecánicas, procedimientos legales ni criterio profesional cuando haga falta verificación presencial.

## 7. Seguridad y privacidad

- El modelo no decide sus propios permisos.
- Las herramientas comprueban permisos del usuario en cada llamada.
- Acciones de escritura requieren confirmación explícita y validación final.
- Consultas y respuestas no deben incluir credenciales, tokens ni datos de otros usuarios.
- El envío a un proveedor externo debe limitarse al mínimo contexto necesario y estar claramente identificado en la configuración.
- El modo local no transmite información.
- Errores del proveedor no deben interrumpir la app ni alterar registros.
- Toda herramienta devuelve resultado verificable; el modelo no puede simularlo.

## 8. Implementación por etapas

### Etapa A — Orquestador local
Separar el flujo de `smeAssistantReply` en clasificador de intención, recuperación contextual, política, propuestas de herramientas y respuesta. Mantener las funciones actuales como herramientas/adaptadores. No cambiar comportamiento operativo existente sin pruebas de regresión.

### Etapa B — Interfaz de proveedor
Crear un contrato de proveedor sin credenciales ni URL codificadas. Implementar primero proveedor nulo/local y pruebas de timeout, desconexión, respuesta inválida y fallback.

### Etapa C — Integración conectada segura
Solo después de disponer de un intermediario seguro y configuración explícita. No llamar a APIs directamente desde el APK con una clave embebida.

### Etapa D — Memoria contextual
Separar memoria de conversación, contexto de sesión y biblioteca de conocimientos aprobados. Cada dato conserva origen, fecha y ámbito.

### Etapa E — Evaluación
Crear casos de prueba reales del taller: consultas ambiguas, diagnósticos con datos incompletos, presupuestos sin precio, usuarios sin permisos, órdenes relacionadas, conocimientos contradictorios, desconexión y fallos del proveedor.

## 9. Criterios para considerar útil el motor

- Las funciones actuales siguen disponibles y respetan permisos.
- Una consulta nueva puede pedir aclaración en lugar de inventar.
- El motor explica qué datos utilizó y qué desconoce.
- Ninguna acción de escritura ocurre sin autorización y confirmación.
- La caída de Internet no bloquea el asistente local.
- No hay secretos de proveedor dentro del cliente.
- Las pruebas automatizadas cubren rutas locales, conectadas y de fallback.

## 10. Próximo cambio de código

El siguiente cambio debe extraer el flujo actual de `smeAssistantReply` hacia un orquestador local sin alterar las acciones existentes. Después se agrega el contrato de proveedor. La integración con un modelo remoto no debe simularse ni habilitarse hasta contar con una infraestructura segura.
