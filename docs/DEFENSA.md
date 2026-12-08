# Guía de defensa — Taller 5 IoT
## HidroSense, monitoreo ambiental y nivel de agua

### Objetivo

El ESP32 captura temperatura, humedad y nivel de agua. Cada 10 segundos envía un JSON al backend por HTTP. Las mediciones se almacenan en MongoDB. El frontend ofrece un estado actual, histórico, promedios por hora, tendencia y alarmas; Redis sirve el mismo resultado a las consultas repetidas para no recalcularlo continuamente.

### Esquema de MongoDB (documental)

Base: taller_iot. Colección: mediciones. Cada documento representa una medición recibida. Ejemplo conceptual de mongosh (fecha BSON Date, no texto):

```javascript
{
  _id: ObjectId("507f1f77bcf86cd799439011"),
  deviceId: "esp32_1",
  temperatura: 25.50,
  humedad: 63.20,
  nivelAgua: 3,
  fecha: ISODate("2026-12-08T01:00:00Z")
}
```

| Campo | Tipo | Explicación |
|---|---|---|
| _id | ObjectId | Identifica un documento, generado automáticamente |
| deviceId | string | Identificador del ESP32 |
| temperatura | double | Grados Celsius, redondeo a 2 decimales |
| humedad | double | Porcentaje 0 a 100, 2 decimales |
| nivelAgua | int | 0 a 4; se multiplica por 25 para obtener porcentaje |
| fecha | BSON Date UTC | Fecha y hora en que el servidor recibió el dato |

JSON no conserva ceros de presentación: 25.5 es el mismo valor numérico que 25.50; en la interfaz se muestran 2 decimales. El ESP32 no manda un timestamp; el backend asigna el momento de recepción.

El esquema es flexible, aunque FastAPI valida su estructura antes de almacenar. No usamos una colección por sensor, sino el identificador como campo. El índice compuesto `{deviceId:1, fecha:-1, _id:-1}` facilita ordenar y filtrar por dispositivo y resolver empates de tiempo. Para calcular promedio por hora se filtran las últimas 24 horas y se agrupa con $dateTrunc y $avg.

Mongo se levanta con la imagen mongo:8.0 y volumen mongo_data: el backend crea la base/colección al crear el índice y guarda los documentos. El volumen conserva el historial aun si se recrea el contenedor (no usar down -v).

### Esquema de Redis (clave-valor)

- Clave: `iot:dashboard:esp32_1` (una por dispositivo consultado).
- Tipo Redis: String que contiene un JSON; TTL: 20 segundos.
- Valor: datos calculados del panel (actual, historico, promediosPorHora, alertas, tendenciaTemperatura, deviceId). Ejemplo abreviado:

```json
{
  "deviceId":"esp32_1",
  "actual":{"deviceId":"esp32_1","temperatura":25.5,"humedad":63.2,"nivelAgua":3,"fecha":"2026-12-08T01:00:00+00:00"},
  "historico":[{"deviceId":"esp32_1","temperatura":25.5,"humedad":63.2,"nivelAgua":3,"fecha":"2026-12-08T01:00:00+00:00"}],
  "promediosPorHora":[{"hora":"2026-12-08T01:00:00+00:00","temperaturaPromedio":25.5,"humedadPromedio":63.2,"cantidad":1}],
  "alertas":[],
  "tendenciaTemperatura":null
}
```

El campo fuente de la respuesta HTTP se añade según dónde se obtuvo, no se almacena en la clave.

**Justificación:** un sensor envía cada 10 s, pero el navegador consulta cada 2 s. Sin caché, cada navegador repetiría la consulta y agregación de MongoDB incluso si los datos no cambian. Redis guarda el resultado temporal en memoria, lo entrega rápido y reduce esas consultas. La lista de dispositivos se sigue consultando en MongoDB. MongoDB es la fuente de verdad; Redis es una segunda BD complementaria, no copia histórica permanente.

Patrón cache-aside:
1. GET del dashboard: buscar clave en Redis.
2. Si existe, responder desde Redis (hit).
3. Si no existe, consultar historial y cálculo en MongoDB (miss), guardar JSON en Redis por 20 s y responder.
4. Al recibir POST: guardar primero en MongoDB y borrar la clave del dispositivo (invalidación).
5. Siguiente GET recalcula e inserta el nuevo resultado, no hay que esperar al TTL.
6. Si Redis no responde, se usa MongoDB; el caché se reconstruye al recuperarse. Si una invalidación falla, una entrada ya existente caduca como máximo al finalizar su TTL.

No mostramos cifras de rendimiento medidas sin hacer un benchmark. Podemos demostrar el hit y miss porque el JSON indica fuente: mongodb/redis.

## Arquitectura del sistema (despliegue)

![Sistema](arquitectura-sistema.png)

Se refiere a qué componentes, dispositivos, redes y contenedores existen y cómo se comunican: ESP32 y navegador externos → URL HTTPS temporal Cloudflare → cloudflared en el PC → Nginx frontend por puerto 8080 → FastAPI por red interna puerto 8000 → MongoDB 27017 y Redis 6379. Solo el puerto 8080 está publicado en localhost; las bases se quedan internas. El navegador consulta el mismo dominio: Nginx sirve HTML/CSS/JS y reenvía API, no hay que configurar CORS para este despliegue.

## Arquitectura del software (organización lógica)

![Software](arquitectura-software.png)

Es un backend por capas, con presentación web separada. No son microservicios independientes de negocio: es un backend modular único y una aplicación frontend.
- Presentación: frontend/index.html, style.css, app.js (polling y render).
- API/controlador: backend/app/main.py (rutas HTTP, status, lifespan).
- Validación: backend/app/schemas.py (Pydantic, rangos y tipos).
- Servicios: backend/app/service.py (reglas, alertas, tendencia, coordinación entre bases, invalidación de caché).
- Persistencia: backend/app/repositories.py (MongoRepository, RedisCache).
- Infraestructura: compose.yaml, Dockerfiles, nginx.conf. Las bases son componentes de infraestructura, no capas del código.
- Pruebas: tests/test_api.py y tests/integration.py.

El servicio no necesita saber detalles de conexión o comandos de cada BD. Usa las operaciones definidas por los repositorios. Eso permite reutilizar dobles en memoria en pruebas unitarias. El backend corre en un solo proceso (un worker), con RLock para evitar carreras entre invalidación y escritura de caché. No escalar a múltiples workers sin diseñar coordinación distribuida.

### Endpoints

| Método | Ruta | Uso |
|---|---|---|
| POST | /sensor-data | Recibe JSON exacto del profesor. Guarda; responde 201. |
| GET | /api/devices | Devuelve identificadores registrados |
| GET | /api/dashboard?deviceId=esp32_1 | Actual, histórico 10, promedios, alertas, tendencia y fuente |
| GET | /api/health | Estado MongoDB y Redis; HTTP 503 si Mongo no responde |
| GET | /docs | Swagger para probar la API |

422: datos inválidos. 503: error de almacenamiento o consulta. Si Redis falla, el backend está degradado pero Mongo permite seguir operando.

### Creatividad
- Estanque visual con nivel de 0 a 100%; humedad con barra.
- Gráfico de temperatura de últimas 10 lecturas, cada punto es un registro (eje X por orden, no escala temporal continua).
- Historial con fecha local y promedio por cada hora UTC mostrado en la hora del navegador.
- Diferencia entre la última temperatura y anterior (no predicción).
- Alertas de temperatura > 35 °C y agua ≤25 %.
- Señal perdida: más de 30 segundos sin nueva lectura; no es fallo de la API.
- Selección de múltiples dispositivos con caché independiente.
- Indicador del origen de la consulta para demostrar uso de Redis.

Los umbrales 35 °C, 25 % y 30 s son decisiones de diseño del taller, no estándares ambientales. Las alertas representan solo el estado de la última lectura; no son notificaciones externas.

## Guion para exponer (8–10 minutos)

1. (1 min) Presentar el objetivo y JSON/periodicidad del ESP32.
2. (1 min) Mostrar la arquitectura del sistema: componentes e infraestructura.
3. (1 min) Mostrar arquitectura de software y responsabilidades de las capas.
4. (1 min) Mostrar `docker compose ps`, explicar cómo se descargaron las imágenes y volumen.
5. (2 min) Mostrar panel vacío o datos demo claramente identificados; mandar POST normal desde Swagger, verificar la lectura, histórico, gráfico y porcentaje.
6. (1 min) Mostrar mongosh, documento e índice. Mostrar Redis GET y TTL, explicar hit/miss e invalidación.
7. (1 min) Enviar 38 °C + nivelAgua=1; mostrar alertas; 5 devuelve 422.
8. (1 min) Mostrar URL pública real y hacer envío desde otra red / equipo del profesor. Seleccionar esp32_1 cuando llegue. Mostrar resultados de pruebas ya ejecutadas.

Distribución para cuatro integrantes: infraestructura (Docker/túnel), backend/MongoDB, Redis/lógica, frontend/creatividad. Todos deben conocer las dos arquitecturas.

## Preguntas probables del profesor

**¿Por qué no guardarlo todo en Redis?** Es memoria rápida pero el caché expira; queremos historial duradero. MongoDB persiste documentos y soporta agregaciones.

**¿Por qué MongoDB y no SQL?** La pauta exige MongoDB. Además cada lectura es un documento autocontenido que se corresponde con un JSON y no necesita joins.

**¿Qué significa TTL?** Tiempo de vida de una clave. Redis la elimina automáticamente 20 s después de guardarla; no esperamos ese plazo para actualizar porque invalidamos tras cada POST.

**¿Qué ocurre si Redis se cae?** El caché es auxiliar. Se consulta MongoDB y se sigue almacenando; el servicio informa redis=false en health. Pueden existir datos cacheados brevemente si falló la invalidación.

**¿Qué ocurre si MongoDB se cae?** El POST devuelve 503; no se responde éxito si no se pudo persistir. El frontend indica sin conexión si no puede consultar. No se usa Redis como reemplazo de la persistencia.

**¿Qué pasa con dos dispositivos?** Se identifican con deviceId, indexamos por dicho campo y cada uno tiene su propia clave. No mezclamos historiales.

**¿Por qué polling y no WebSocket?** Cada sensor publica solo cada 10 s. Polling cada 2 s es sencillo de implementar y depurar; Redis reduce consultas repetidas. WebSockets serían útiles si la escala o latencia requerida fuera mayor. No es latencia cero: hay espera de polling y red.

**¿Qué diferencia hay entre las arquitecturas?** La primera describe los componentes que se despliegan y su comunicación física/lógica por red; la segunda describe la organización interna del código y responsabilidades.

**¿Qué hace Pydantic?** Valida y convierte el cuerpo según el esquema; los números deben ser números JSON y nivelAgua debe ser entero 0-4. Solicitudes inválidas obtienen 422 antes de guardar.

**¿Cómo calculas el promedio?** MongoDB filtra las mediciones de últimas 24 h, agrupa por hora con dateTrunc y utiliza avg para cada grupo. N indica cuántas muestras hay.

**¿Cómo se genera la fecha?** En el servidor al recibir cada POST; UTC evita ambigüedad en la BD, la interfaz convierte a hora local. No es necesariamente el instante de lectura física.

**¿Qué significa HTTP 201?** Se creó un registro; se responde después de que Mongo confirma la inserción.

**¿Qué asegura el índice?** Acelera traer las últimas lecturas de un dispositivo, pero añade algo de costo en escrituras y almacenamiento.

**¿Qué pasa si se corta Internet?** El panel local funciona si Docker está levantado; el profesor remoto no puede enviar al túnel. El proyecto no puede recuperar datos que nunca llegaron.

**¿Qué provee Cloudflare?** Una URL HTTPS temporal hacia el servidor local; no es GitHub ni una BD. Conserva el path POST /sensor-data y redirige al frontend/proxy.

**¿Es apto para producción?** Es una demostración académica. Faltan autenticación de sensores, control de abuso, seguridad y despliegue duradero, políticas de retención y coordinación multinstancia. No se expone directamente ninguna base de datos.

## Checklist según la rúbrica

- [ ] MongoDB: mostrar contenedor activo, volumen y documentos reales.
- [ ] Esquemas: demostrar documento Mongo, clave y valor Redis, TTL.
- [ ] Justificar segunda BD: explicar menos agregaciones y observar fuente.
- [ ] Arquitectura del sistema: mostrar diagrama de despliegue.
- [ ] Arquitectura del software: mostrar diagrama de capas.
- [ ] Funciona: pruebas unitarias + integración real + demo local + POST público.
- [ ] Creatividad: estanque, alertas, histórico, gráfico, tendencia, promedios y señal caída.

Guardar capturas de la ejecución de las pruebas y del panel con lecturas del ESP32 real al momento de presentar. No inventar capturas, URL pública o resultados de integración.
