# HidroSense · Taller 5 de Conexión IoT

HidroSense recibe mediciones de temperatura, humedad y nivel de agua de un ESP32 cada 10 segundos. El panel consulta la API cada 2 segundos y muestra la última lectura, un gráfico con las últimas 10 mediciones, la tendencia de temperatura y los promedios horarios de las últimas 24 horas.

## Ejecutar en Windows

Abre Docker Desktop en modo de contenedores Linux. Desde PowerShell, en la carpeta que contiene `compose.yaml`, ejecuta:

```powershell
docker compose up -d --build --wait
docker compose ps
Invoke-RestMethod http://localhost:8080/api/health
```

Cuando `mongodb` y `redis` indiquen `True`, abre el [panel local](http://localhost:8080). Para probarlo sin el ESP32, ejecuta el simulador y selecciona `esp32_demo` en el panel:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\simular.ps1
```

El simulador genera datos sintéticos. Con `-Alertas` genera temperaturas superiores a 35 °C y niveles de agua de hasta el 25 %. Detén el simulador con `Ctrl+C`. Para apagar el proyecto y conservar el historial, ejecuta `docker compose stop`.

## Envío desde el ESP32

El dispositivo envía `POST /sensor-data` con `Content-Type: application/json` y un cuerpo como este:

```json
{"deviceId":"esp32_1","temperatura":25.50,"humedad":63.20,"nivelAgua":3}
```

La temperatura y la humedad admiten hasta dos decimales. La humedad va de 0 a 100 y `nivelAgua` es un entero de 0 a 4. El valor `3` se muestra como 75 %. La API responde `201` al guardar la lectura y `422` si falla la validación. Puedes probar el envío desde [Swagger](http://localhost:8080/docs).

Para la presentación, con `cloudflared` instalado, abre otra terminal y ejecuta:

```powershell
cloudflared tunnel --url http://127.0.0.1:8000
```

Entrega al profesor la URL HTTPS que aparezca, seguida de `/sensor-data`. El túnel lleva las peticiones a FastAPI. El presentador abre el panel en `localhost:8080`. Mantén la terminal abierta durante la demostración y cierra el túnel con `Ctrl+C` al terminar.

## Tecnologías y almacenamiento

- **FastAPI y Pydantic** reciben y validan el JSON. **Nginx** sirve el frontend de HTML, CSS y JavaScript y reenvía sus consultas a FastAPI. Docker Compose conecta los cuatro servicios. Solo el panel (8080) y la API (8000) se publican en la interfaz local `127.0.0.1`.
- **MongoDB** guarda cada lectura con su fecha de recepción UTC en `taller_iot.mediciones`. Un índice por dispositivo y fecha facilita consultar las lecturas recientes. MongoDB calcula los promedios horarios y conserva los documentos en el volumen `mongo_data`.
- **Redis** guarda el resultado del panel por dispositivo, por ejemplo en `iot:dashboard:esp32_1`. Si la clave existe, la API devuelve esa respuesta. Si falta, consulta MongoDB y guarda el resultado en Redis durante 20 segundos. Cada POST que se guarda en MongoDB invalida la clave del dispositivo para que el siguiente GET incluya la nueva lectura.

El diagrama del sistema muestra las conexiones entre componentes. El de software muestra cómo se reparten las responsabilidades del código. [Arquitectura del sistema](docs/arquitectura-sistema.png) · [Arquitectura del software](docs/arquitectura-software.png)

## Pruebas

Con el proyecto en ejecución, corre las pruebas unitarias del backend y la integración a través de Nginx con MongoDB y Redis reales:

```powershell
docker compose exec backend python -m unittest discover -s tests -v
docker compose exec backend python -m tests.integration
```

Para ejecutar la prueba de renderizado del frontend, usa Node.js desde la raíz del proyecto:

```powershell
node --test frontend/tests/render.test.js
```

## Declaración de uso de inteligencia artificial

Se utilizaron ChatGPT y Codex en Orca para generar y revisar código, preparar documentación y ejecutar pruebas del proyecto. La demostración del envío público por Cloudflare, la actualización del panel y la activación de ambas alertas se comprobó manualmente.
