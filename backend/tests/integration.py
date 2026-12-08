"""Ejecutar dentro del backend de Docker: python -m tests.integration.
Valida HTTP a través del frontend/nginx, MongoDB y Redis reales.
Solo crea y elimina registros de un dispositivo de prueba con identificador único.
"""
import json
import os
import uuid
from datetime import datetime
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from pymongo import MongoClient
from redis import Redis

BASE = "http://frontend"
DEVICE = "test-" + uuid.uuid4().hex
mongo = MongoClient(os.environ["MONGO_URL"])
collection = mongo[os.environ["MONGO_DATABASE"]]["mediciones"]
cache = Redis.from_url(os.environ["REDIS_URL"], decode_responses=True)
key = "iot:dashboard:" + DEVICE


def call(path, payload=None):
    req = Request(BASE+path, data=json.dumps(payload).encode() if payload is not None else None,
                  headers={"Content-Type":"application/json"})
    with urlopen(req, timeout=10) as response:
        return response.status, json.loads(response.read())


def main():
    try:
        with urlopen(BASE, timeout=10) as response:
            assert b"HidroSense" in response.read()
        assert call("/api/health")[1] == {"mongodb":True,"redis":True}
        good = {"deviceId":DEVICE, "temperatura":25.5, "humedad":63.2, "nivelAgua":3}
        assert call("/sensor-data",good)[0] == 201
        assert collection.count_documents({"deviceId":DEVICE}) == 1
        assert isinstance(collection.find_one({"deviceId":DEVICE})["fecha"],datetime)
        path = "/api/dashboard?deviceId="+DEVICE
        first = call(path)[1]
        assert first["fuente"] == "mongodb"
        assert first["actual"]["temperatura"] == 25.5
        assert first["promediosPorHora"][0]["temperaturaPromedio"] == 25.5
        assert 0 < cache.ttl(key) <= 20
        assert call(path)[1]["fuente"] == "redis"
        assert call("/sensor-data",{**good,"temperatura":37,"nivelAgua":1})[0] == 201
        assert not cache.exists(key)
        latest = call(path)[1]
        assert latest["fuente"] == "mongodb"
        assert latest["actual"]["temperatura"] == 37
        assert latest["tendenciaTemperatura"] == 11.5
        assert len(latest["promediosPorHora"]) >= 1
        assert sum(p["cantidad"] for p in latest["promediosPorHora"]) == 2
        assert {a["tipo"] for a in latest["alertas"]} == {"temperatura","agua"}
        assert DEVICE in call("/api/devices")[1]["devices"]
        try:
            call("/sensor-data",{**good,"nivelAgua":5})
            raise AssertionError("Se aceptó nivel inválido")
        except HTTPError as exc:
            assert exc.code == 422
        assert collection.count_documents({"deviceId":DEVICE}) == 2
        print("OK: frontend, proxy, POST, MongoDB, agregación, Redis, invalidación, alertas y validación.")
    finally:
        collection.delete_many({"deviceId":DEVICE})
        cache.delete(key)
        mongo.close()
        cache.close()


if __name__ == "__main__":
    main()
