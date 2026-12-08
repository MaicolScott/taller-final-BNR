"""Acceso a MongoDB (persistencia) y Redis (caché)."""
import json
import logging
from datetime import datetime, timedelta, timezone

from pymongo import DESCENDING, MongoClient
from pymongo.errors import PyMongoError
from redis import Redis
from redis.exceptions import RedisError

log = logging.getLogger(__name__)


def serializar(documento):
    if documento is None:
        return None
    dato = dict(documento)
    dato.pop("_id", None)
    if isinstance(dato.get("fecha"), datetime):
        dato["fecha"] = dato["fecha"].isoformat()
    return dato


class MongoRepository:
    def __init__(self, url, database):
        self.client = MongoClient(url, tz_aware=True, serverSelectionTimeoutMS=3000)
        self.collection = self.client[database]["mediciones"]
        self.collection.create_index([
            ("deviceId", 1), ("fecha", DESCENDING), ("_id", DESCENDING)
        ], name="device_fecha")

    def ping(self):
        try:
            return bool(self.client.admin.command("ping")["ok"])
        except PyMongoError:
            return False

    def insert(self, document):
        # Copiamos para que PyMongo no añada ObjectId al objeto de respuesta.
        self.collection.insert_one(dict(document))

    def devices(self):
        return sorted(self.collection.distinct("deviceId"))

    def dashboard(self, device):
        history = list(self.collection.find(
            {"deviceId": device}, {"_id": 0}
        ).sort([("fecha", DESCENDING), ("_id", DESCENDING)]).limit(10))

        since = datetime.now(timezone.utc) - timedelta(hours=24)
        hourly = list(self.collection.aggregate([
            {"$match": {"deviceId": device, "fecha": {"$gte": since}}},
            {"$group": {
                "_id": {"$dateTrunc": {"date": "$fecha", "unit": "hour", "timezone": "UTC"}},
                "temperaturaPromedio": {"$avg": "$temperatura"},
                "humedadPromedio": {"$avg": "$humedad"},
                "cantidad": {"$sum": 1}
            }},
            {"$sort": {"_id": 1}}
        ]))
        return {
            "history": [serializar(item) for item in history],
            "hourly": [{
                "hora": h["_id"].isoformat(),
                "temperaturaPromedio": round(h["temperaturaPromedio"], 2),
                "humedadPromedio": round(h["humedadPromedio"], 2),
                "cantidad": h["cantidad"]
            } for h in hourly]
        }

    def close(self):
        self.client.close()


class RedisCache:
    def __init__(self, url):
        self.client = Redis.from_url(url, decode_responses=True,
                                     socket_timeout=1, socket_connect_timeout=1)

    @staticmethod
    def key(device):
        return f"iot:dashboard:{device}"

    def ping(self):
        try:
            return bool(self.client.ping())
        except RedisError:
            return False

    def get(self, device):
        try:
            raw = self.client.get(self.key(device))
            return json.loads(raw) if raw else None
        except (RedisError, ValueError):
            log.warning("Redis no disponible o contenido inválido; se consulta MongoDB.")
            return None

    def set(self, device, value):
        try:
            self.client.set(self.key(device), json.dumps(value, allow_nan=False), ex=20)
        except RedisError:
            log.warning("No se pudo guardar el caché.")

    def invalidate(self, device):
        try:
            self.client.delete(self.key(device))
        except RedisError:
            log.warning("No se pudo invalidar Redis; la entrada caduca en 20 segundos.")

    def close(self):
        self.client.close()
