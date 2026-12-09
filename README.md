# HidroSense — Taller 5: Conexión IoT

Sistema de monitoreo ambiental y del nivel de agua para el ESP32 del profesor. Dos proyectos independientes (backend y frontend), un despliegue reproducible con Docker Compose.

**Importante:** este repositorio ya contiene la implementación. Debes probarla en tu PC con Docker, publicar temporalmente el endpoint y mostrar evidencia real al profesor. No se requiere programar el ESP32: el profesor lo enviará.

## 1. Instalación en Windows (solo una vez)

En tu Ryzen 5 7600X, descarga la versión **Windows AMD64/x86-64** de Docker Desktop.

1. Instala Docker Desktop: https://docs.docker.com/desktop/setup/install/windows-install/
2. Si pide WSL 2, abre PowerShell como administrador y ejecuta `wsl --install` (si ya está instalado, `wsl --update`). Reinicia si lo solicita. Usa contenedores Linux.
3. Inicia Docker Desktop y espera a que el motor esté funcionando.
4. Descarga Git si no lo tienes: https://git-scm.com/download/win
5. Descarga Cloudflared desde el Campus o desde https://developers.cloudflare.com/tunnel/downloads/ (Windows 64-bit MSI o ejecutable). Con el MSI, vuelve a abrir la terminal y verifica `cloudflared --version`. Con el EXE, renómbralo a cloudflared.exe y ejecútalo indicando su ruta completa.
6. Opcional: GitHub Desktop https://desktop.github.com/ para publicar el repositorio desde una interfaz gráfica.

No necesitas instalar MongoDB, Redis, Python ni Node.js por separado si utilizas Docker. Las imágenes de Mongo y Redis se descargan automáticamente. No necesitas Atlas, Railway, dominio ni tarjeta de crédito para esta demostración local con Quick Tunnel.

Verifica en PowerShell (desde Windows, no hace falta usar WSL directamente):

```powershell
docker --version
docker compose version
docker info
git --version
```

Si Docker falla por virtualización, revisa que SVM esté habilitado en BIOS y que WSL 2 funcione. No cambies configuraciones del PC sin saber qué hacen.

## 2. Abrir el proyecto en Orca + Codex

1. Extrae el ZIP completo, por ejemplo en `C:\Dev\GitHub\taller-iot` (la carpeta raíz contiene compose.yaml).
2. En Orca, agrega/abre esa carpeta como proyecto desde el botón + junto a Proyectos. En tu captura estaba seleccionado ~ (la carpeta de usuario); NO trabajes ahí.
3. Selecciona el proyecto taller-iot y abre un agente Codex. Tu captura ya mostraba un chat Codex, por lo cual no necesitas cambiar de proveedor.
4. Si no existe repo Git, desde el terminal de esa carpeta ejecuta `git init -b main`.
5. Pega el contenido de [PROMPT_ORCA.md](PROMPT_ORCA.md) al agente. El archivo AGENTS.md y los documentos dan contexto persistente, aun si ese Codex no conoce esta conversación.
6. Dale permiso únicamente a cambios y comandos de este proyecto. No le facilites contraseñas ni tokens.

## 3. Levantar el proyecto

Abre una terminal PowerShell en la carpeta que contiene compose.yaml. Por ejemplo:

```powershell
cd C:\Dev\GitHub\taller-iot
docker compose up -d --build --wait
docker compose ps
```

Si tu ruta es diferente, cambia la del comando cd. La primera vez descarga las cuatro imágenes y construye el backend. Puede demorar varios minutos.

Abre:
- Panel: http://localhost:8080
- API Swagger: http://localhost:8080/docs
- Salud: http://localhost:8080/api/health

Respuesta esperada de salud:

```json
{"mongodb":true,"redis":true}
```

El panel estará vacío hasta recibir un dato. Los cuatro servicios deben figurar activos y Mongo, Redis y backend saludables. Si tienes problemas, `docker compose logs --tail 100`.

## 4. Prueba manual y automática

### Prueba manual sin el ESP32

En otra terminal:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\probar.ps1
```

O usa Swagger: abre /docs, expande POST /sensor-data, pulsa Try it out, copia el JSON y Execute:

```json
{
  "deviceId": "esp32_demo",
  "temperatura": 25.50,
  "humedad": 63.20,
  "nivelAgua": 3
}
```

Respuesta esperada HTTP 201. En el navegador se debería mostrar 25,50 °C, 63,20 % y estanque al 75 %. Comprueba que nivelAgua=5 retorna 422 y que no se guarda.

### Simulador (cada 10 segundos)

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\simular.ps1
```

Mantén esa ventana abierta. Genera datos sintéticos normales con deviceId esp32_demo; no son lecturas reales. En navegador, selecciona esp32_demo. Pulsa Ctrl+C para parar.

Para simular alertas (primero detén el anterior):

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\simular.ps1 -Alertas
```

Se mostrarán alertas por temperatura > 35 °C y agua ≤ 25 %. Tras detener el simulador, pasados 30 segundos sin datos el panel señalará que el sensor no tiene señal.

### Pruebas automatizadas

```powershell
docker compose exec backend python -m unittest discover -s tests -v
docker compose exec backend python -m tests.integration
```

La primera orden prueba la API y la lógica usando dobles en memoria. Antes de ejecutar la segunda, cierra el panel web y detén el simulador para evitar interferencias. La segunda usa MongoDB y Redis reales, verifica el proxy, POST, persistencia, agregaciones, caché e invalidación, y elimina únicamente los datos con un ID de prueba aleatorio que ella misma creó.

**No digas que la integración real pasó si aún no has ejecutado la segunda orden.**

## 5. Ver las bases de datos (para exponer)

MongoDB, desde una terminal:
```powershell
docker compose exec mongo mongosh taller_iot
```

Dentro de mongosh:
```javascript
show collections
db.mediciones.find().sort({fecha:-1}).limit(10)
db.mediciones.countDocuments()
db.mediciones.getIndexes()
exit
```

Redis, con el panel abierto y el simulador activo:
```powershell
docker compose exec redis redis-cli
```

Dentro de redis-cli:
```
SCAN 0 MATCH iot:dashboard:* COUNT 100
GET iot:dashboard:esp32_demo
TTL iot:dashboard:esp32_demo
exit
```

La clave aparecerá al consultar el panel (puede desaparecer al recibir otro POST o caducar). Espera 2 segundos y vuelve a consultar GET si retorna nil. TTL indica segundos restantes y -2 indica que la clave no existe.

Para comprobar aciertos y fallos de caché, consulta varias veces:
```powershell
Invoke-RestMethod "http://localhost:8080/api/dashboard?deviceId=esp32_demo" | Select-Object fuente
Invoke-RestMethod "http://localhost:8080/api/dashboard?deviceId=esp32_demo" | Select-Object fuente
```

Si el panel ya está consultando, ambas pueden indicar redis: eso es normal. Para demostrar una secuencia inequívoca, cierra el panel, detén el simulador, ejecuta probar.ps1 (inserta un dato e invalida), y repite la consulta sin esperar 20 segundos.

## 6. Publicar para el profesor (Cloudflare Tunnel)

Con Docker y el panel funcionando, abre una terminal NUEVA:

```powershell
cloudflared tunnel --url http://127.0.0.1:8000
```

Si descargaste un ejecutable manual: `& "C:\ruta\cloudflared.exe" tunnel --url http://127.0.0.1:8000`.

Cloudflare imprimirá una URL HTTPS temporal, por ejemplo `https://nombre-aleatorio.trycloudflare.com`. No copies ese ejemplo; usa tu URL real.

Entrega al profesor:
- Panel del presentador: http://localhost:8080
- Ingreso: https://TU-URL.trycloudflare.com/sensor-data (método POST)
- Swagger: https://TU-URL.trycloudflare.com/docs
- Cuerpo JSON exacto de la consigna (los valores son números, no comillas).

Prueba la URL pública desde otro dispositivo (por ejemplo celular con datos móviles) y realiza un POST desde PowerShell antes de presentarla:
```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\probar.ps1 -BaseUrl "https://TU-URL.trycloudflare.com"
```

Confirma con el profesor si su ESP32 o su emisor admite HTTPS y el puerto 443. Puedes usar POST desde su computador y red para comprobar antes del taller. El ESP32 del profesor debe utilizar la URL pública, no localhost.

El equipo debe permanecer encendido y cloudflared ejecutándose durante la actividad. Quick Tunnel no garantiza disponibilidad, no necesita cuenta ni dominio y su URL cambia cuando se reinicia. La publicación deja de funcionar al cerrarlo. No compartas públicamente datos sensibles. El POST no pide token para ser compatible con el profesor: cualquiera con la URL puede enviar datos, por eso es solo para demostración y debes cerrar el túnel al terminar.

## 7. GitHub — recomendado, no obligatorio en la pauta

Un solo repositorio privado para ambos proyectos es suficiente: backend/ y frontend/ tienen Dockerfile independientes. No necesitas crear dos repositorios. GitHub almacena el código; no sustituye al servidor donde corre el proyecto.

Desde GitHub, crea un repositorio vacío privado llamado taller-iot (sin README ni gitignore iniciales). Si Orca ya creó Git, no repitas git init.

```powershell
git status
git init -b main
git add .
git commit -m "Implementar taller 5 IoT con MongoDB y Redis"
git remote add origin https://github.com/TU-USUARIO/taller-iot.git
git push -u origin main
```

Cambia TU-USUARIO por el nombre real de tu cuenta (si aún usas javierdkn, verifica en GitHub que sea correcto). Si origin ya existe, verifica `git remote -v` antes de modificarlo. Sigue la autenticación segura de Git Credential Manager. Invita a tus compañeros desde Settings → Collaborators. No subas contraseñas ni datos de MongoDB.

Con cambios posteriores: `git add .`, `git commit -m "Descripción del cambio"`, `git push`.

## 8. Arquitecturas y defensa

Consulta [docs/DEFENSA.md](docs/DEFENSA.md), [arquitectura del sistema](docs/arquitectura-sistema.png) y [arquitectura de software](docs/arquitectura-software.png). Allí están el esquema de cada base, la explicación del código, preguntas probables y guion de presentación.

## 9. Solución a problemas comunes

| Problema | Qué revisar |
|---|---|
| Docker daemon no responde | Abre Docker Desktop. Espera motor activo; revisa docker info. |
| Puerto 8080 ocupado | Cambia únicamente el puerto del host en compose.yaml a 8081 y sustituye 8080 en la dirección del panel. |
| Backend unhealthy | docker compose logs backend mongo redis |
| Panel vacío | Envía una medición desde Swagger o simulador, revisa el dispositivo seleccionado. |
| 422 | JSON con campos exactos, números sin comillas y nivelAgua entero de 0 a 4. |
| 503 | Revisa disponibilidad de MongoDB y registros del backend. |
| Redis caído | API recupera datos desde MongoDB; al reiniciar Redis, el caché se reconstruye. |
| Tunnel 502 | Verifica primero http://127.0.0.1:8000/api/health y que Docker esté levantado. |
| Cloudflared no reconocido | Reabre terminal o usa ruta completa al EXE. |
| Cambié código, no se refleja | docker compose up -d --build --wait |
| Orca no encuentra compose.yaml | Selecciona la carpeta raíz extraída, no el home ni backend/ únicamente. |

## 10. Apagar o volver a levantar

Ctrl+C en el túnel y simulador, luego:
```powershell
docker compose down
```

Después `docker compose up -d --build --wait` para volver a abrirlo. MongoDB conserva sus datos en el volumen mongo_data. Redis se puede reconstruir. No agregues `-v` a down salvo cuando quieras borrar conscientemente el historial.

## Referencias oficiales

- Docker Desktop: https://docs.docker.com/desktop/setup/install/windows-install/
- MongoDB: https://www.mongodb.com/docs/manual/
- Redis en Docker: https://redis.io/docs/latest/operate/oss_and_stack/install/install-stack/docker/
- Quick Tunnels: https://developers.cloudflare.com/tunnel/get-started/quick-tunnels/
- GitHub: https://docs.github.com/en/migrations/importing-source-code/using-the-command-line-to-import-source-code/adding-locally-hosted-code-to-github

Si Swagger se queda en blanco por bloqueo del CDN, sigue con scripts/probar.ps1: la API no depende de Swagger para funcionar.
