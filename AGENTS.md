# Contexto para Codex / Orca
Trabajamos en el Taller 5 de Conexión IoT, para Javier Dinamarca y su grupo. Este es un proyecto académico en Windows, con PowerShell y Docker Desktop (contenedores Linux). Mantener código sencillo de defender.

## Requisitos que no se pueden romper
- POST /sensor-data, con JSON exacto: {"deviceId":"esp32_1","temperatura":25.50,"humedad":63.20,"nivelAgua":3}
- El ESP32 del profesor enviará cada 10 segundos. nivelAgua es entero 0..4 (multiplicar por 25% para mostrar).
- Backend FastAPI, frontend HTML/CSS/JS, proyectos separados.
- MongoDB guarda todos los registros con fecha de recepción UTC, colección taller_iot.mediciones, índice por dispositivo y fecha.
- Redis es una base clave-valor real usada como caché del panel por 20s; cada POST invalida la clave respectiva. MongoDB es fuente de verdad.
- Polling cada 2 segundos, histórico de 10, promedios horarios últimas 24h, tendencias, alertas y señal perdida.
- Frontend nginx reenvía /sensor-data y /api/ al backend; no renombrar /sensor-data. Panel local 8080 y backend 8000 en loopback para el túnel temporal.
- Las dos bases no se publican en Internet. No introducir autenticación obligatoria para el ESP32 sin confirmar con el profesor. No subir secretos ni borrar historial.

## Workflow
1. Leer README.md, docs/DEFENSA.md y los documentos del profesor en docs/consigna.
2. Ejecutar git status y docker info. Si Docker no está instalado o activo, indicar el bloqueo y cómo corregirlo.
3. Revisar docker compose config y docker compose up -d --build --wait.
4. Ejecutar docker compose ps, docker compose exec backend python -m unittest discover -s tests -v, docker compose exec backend python -m tests.integration.
5. Revisar http://localhost:8080 y /api/health; generar datos usando scripts/probar.ps1 o simular.ps1 (datos sintéticos). Explicar errores antes de tocar el código.
6. No declarar que una prueba pasó si no se ejecutó. No usar mocks como prueba de MongoDB/Redis real.
7. Mantener a Javier informado en español, explicar los cambios por archivo para defensa.
8. No hacer push, publicar repos ni crear túnel público sin autorización de Javier; no borrar volúmenes.
