"""API HTTP: recibe solicitudes y delega las reglas de negocio al servicio."""
import logging
import os
from contextlib import asynccontextmanager
from typing import Annotated
from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.responses import JSONResponse

from .schemas import SensorData
from .service import SensorService

log = logging.getLogger(__name__)


def create_app(service=None):
    @asynccontextmanager
    async def lifespan(app):
        if service is None:
            from .repositories import MongoRepository, RedisCache
            app.state.service = SensorService(
                MongoRepository(os.getenv("MONGO_URL", "mongodb://localhost:27017"),
                                os.getenv("MONGO_DATABASE", "taller_iot")),
                RedisCache(os.getenv("REDIS_URL", "redis://localhost:6379/0"))
            )
        else:
            app.state.service = service
        try:
            yield
        finally:
            if service is None:
                app.state.service.close()

    app = FastAPI(title="Taller 5 - Monitoreo IoT", version="1.0.0", lifespan=lifespan)

    @app.post("/sensor-data", status_code=201)
    def receive_sensor(data: SensorData, request: Request):
        try:
            return {"mensaje": "Medición guardada", "dato": request.app.state.service.register(data)}
        except Exception:
            log.exception("Error guardando la medición")
            raise HTTPException(503, "No fue posible guardar la medición")

    @app.get("/api/devices")
    def get_devices(request: Request):
        try:
            return {"devices": request.app.state.service.devices()}
        except Exception:
            log.exception("Error consultando dispositivos")
            raise HTTPException(503, "MongoDB no disponible")

    @app.get("/api/dashboard")
    def get_dashboard(request: Request, deviceId: Annotated[str, Query(
        min_length=1, max_length=64, pattern=r"^[A-Za-z0-9_.:-]+$"
    )] = "esp32_1"):
        try:
            return request.app.state.service.dashboard(deviceId)
        except Exception:
            log.exception("Error consultando dashboard")
            raise HTTPException(503, "No fue posible consultar el panel")

    @app.get("/api/health")
    def health(request: Request):
        try:
            status = request.app.state.service.health()
        except Exception:
            status = {"mongodb": False, "redis": False}
        # Redis es opcional ante fallos: MongoDB sigue funcionando sin caché.
        code = 200 if status["mongodb"] else 503
        return JSONResponse(status_code=code, content=status)

    return app


app = create_app()
