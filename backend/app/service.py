"""Reglas de negocio: guardar, recuperar, alertar y calcular tendencia."""
from datetime import datetime, timezone
from threading import RLock


class SensorService:
    def __init__(self, repository, cache):
        self.repository = repository
        self.cache = cache
        # Un solo proceso Uvicorn. Evita carreras de lectura/escritura del caché.
        self.lock = RLock()

    def register(self, data):
        with self.lock:
            record = data.model_dump()
            now = datetime.now(timezone.utc)
            record["fecha"] = now.replace(microsecond=(now.microsecond // 1000) * 1000)
            self.repository.insert(record)
            # MongoDB es la fuente de verdad; cada nueva lectura invalida el caché.
            self.cache.invalidate(data.deviceId)
            return {**record, "fecha": record["fecha"].isoformat()}

    def devices(self):
        return self.repository.devices()

    def dashboard(self, device):
        with self.lock:
            cached = self.cache.get(device)
            if cached is not None:
                return {**cached, "fuente": "redis"}

            result = self.repository.dashboard(device)
            history = result["history"]
            latest = history[0] if history else None
            alerts = []
            trend = None
            if latest:
                if latest["temperatura"] > 35:
                    alerts.append({"tipo": "temperatura", "mensaje": "Temperatura superior a 35 °C"})
                if latest["nivelAgua"] <= 1:
                    alerts.append({"tipo": "agua", "mensaje": "Nivel de agua igual o inferior al 25 %"})
                if len(history) > 1:
                    trend = round(latest["temperatura"] - history[1]["temperatura"], 2)
            payload = {
                "deviceId": device, "actual": latest, "historico": history,
                "promediosPorHora": result["hourly"], "alertas": alerts,
                "tendenciaTemperatura": trend
            }
            self.cache.set(device, payload)
            return {**payload, "fuente": "mongodb"}

    def health(self):
        return {"mongodb": self.repository.ping(), "redis": self.cache.ping()}

    def close(self):
        self.repository.close()
        self.cache.close()
