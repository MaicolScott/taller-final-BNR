# Estado de verificación al entregar el código

Ejecutadas en el entorno de preparación:
- 9 pruebas unitarias de API, reglas y caché con repositorios en memoria: OK.
- Compilación de los módulos Python: OK.
- Sintaxis JavaScript (node --check): OK.
- Prueba del render/polling en Node con DOM simulado: OK.
- Referencias JS a los identificadores HTML: OK.
- Parseo del YAML: cuatro servicios, bases y backend sin puertos publicados: OK.

Pendiente en Windows con Docker Desktop:
- docker compose config, build y puesta en marcha de imágenes reales.
- Prueba de integración con MongoDB, Redis y Nginx reales.
- Visualización en un navegador real, conexión del ESP32, Cloudflare y GitHub.

En el entorno de preparación no había motor Docker ni ejecutable Chromium utilizable. No se afirma que las pruebas pendientes hayan pasado. No hay datos de sensores reales ni una URL pública creada. Ver README.md para ejecutar las verificaciones pendientes.
