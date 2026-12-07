# Modelo local del asistente SME — etapa de preparación

## Objetivo de esta etapa
Preparar una única copia del modelo GGUF en el almacenamiento privado de la aplicación. No se habilita todavía la generación de texto: esa responsabilidad queda para el puente JNI de llama.cpp, que debe compilarse y probarse por separado.

## Modelo fijado
- Archivo: `Qwen3-0.6B-Q4_K_M.gguf`
- Tamaño esperado: `484220288` bytes
- SHA-256 esperado: `373db06783953f0981572d008f183eb2167b93304f5adbf7c4ce6ed6a91ee437`
- Distribución: Hugging Face, repositorio `tauqir02/Qwen3-0.6B-GGUF`
- Destino privado: `files/sme-models/`

## Comportamiento de seguridad
1. La URL, el nombre, el tamaño y el SHA-256 son constantes de la app; el cliente no puede proporcionar rutas arbitrarias.
2. Se descarga a un archivo temporal `.part`; no se presenta como instalado hasta verificar tamaño y SHA-256.
3. Una descarga incompleta o corrupta se descarta.
4. Si ya existe una copia válida, no vuelve a descargarla.
5. El modelo no se coloca en almacenamiento público ni se envía información del taller a Hugging Face.
6. La conexión externa se usa únicamente para obtener el archivo del modelo la primera vez (o para reparar una copia inválida).

## Pendiente antes de usar el asistente generativo
- Compilar llama.cpp para `arm64-v8a` con NDK y CMake compatibles.
- Implementar JNI para carga, inferencia, cancelación y liberación de recursos.
- Probar la plantilla de conversación del GGUF y límites de contexto.
- Conectar la generación al proveedor del asistente manteniendo permisos y herramientas aisladas.
- Medir RAM, temperatura, latencia y estabilidad en un S20 FE de 6 GB.
