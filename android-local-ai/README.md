# Motor local SME (etapa JNI)

Este directorio contiene el puente JNI para llama.cpp v1.1.1, limitado a Android arm64-v8a.
El motor mantiene un único modelo/contexto en memoria, usa mmap, contexto acotado (512–4096),
2–4 hilos y libera contexto/modelo en unload. La inferencia recibe texto ya preparado por SME;
no accede a SQLite ni ejecuta herramientas.

La integración de este puente con el plugin Capacitor y el empaquetado final APK deben validarse
en CI y en un dispositivo físico antes de considerarse funcionales.
