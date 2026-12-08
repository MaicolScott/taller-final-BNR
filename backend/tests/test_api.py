"""Pruebas de contrato API y lógica con repositorios en memoria (no son pruebas de las BD reales)."""
import unittest
from fastapi.testclient import TestClient
from app.main import create_app
from app.service import SensorService


class MemoryRepository:
    def __init__(self):
        self.records = []
        self.queries = 0

    def insert(self, doc):
        self.records.append({**doc, "fecha": doc["fecha"].isoformat()})

    def devices(self):
        return sorted({r["deviceId"] for r in self.records})

    def dashboard(self, device):
        self.queries += 1
        records = [r for r in self.records if r["deviceId"] == device]
        return {"history": list(reversed(records))[:10], "hourly": []}

    def ping(self):
        return True


class MemoryCache:
    def __init__(self):
        self.entries = {}
    def get(self, device):
        return self.entries.get(device)
    def set(self, device, value):
        self.entries[device] = value
    def invalidate(self, device):
        self.entries.pop(device, None)
    def ping(self):
        return True


class TestAPI(unittest.TestCase):
    def setUp(self):
        self.repo = MemoryRepository()
        self.cache = MemoryCache()
        self.client = TestClient(create_app(SensorService(self.repo, self.cache)))
        self.client.__enter__()
        self.addCleanup(self.client.__exit__, None, None, None)
        self.valid = {"deviceId": "esp32_1", "temperatura": 25.50, "humedad": 63.20, "nivelAgua": 3}

    def post(self, **changes):
        return self.client.post("/sensor-data", json={**self.valid, **changes})

    def dashboard(self, device="esp32_1"):
        return self.client.get("/api/dashboard", params={"deviceId": device}).json()

    def test_json_correcto(self):
        response = self.post()
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["dato"]["nivelAgua"], 3)
        self.assertIn("fecha", response.json()["dato"])
        self.assertEqual(len(self.repo.records), 1)

    def test_validar_nivel_agua(self):
        for value in [-1, 5, 2.5, "3", True]:
            with self.subTest(value=value):
                self.assertEqual(self.post(nivelAgua=value).status_code, 422)
        self.assertEqual(len(self.repo.records), 0)

    def test_validar_humedad(self):
        self.assertEqual(self.post(humedad=101).status_code, 422)
        self.assertEqual(self.post(humedad=-1).status_code, 422)

    def test_campos_faltantes(self):
        self.assertEqual(self.client.post("/sensor-data", json={"deviceId":"esp32_1"}).status_code, 422)

    def test_alertas_y_tendencia(self):
        self.post()
        self.post(temperatura=37, nivelAgua=1)
        data = self.dashboard()
        self.assertEqual({a["tipo"] for a in data["alertas"]}, {"temperatura", "agua"})
        self.assertEqual(data["tendenciaTemperatura"], 11.5)
        self.assertEqual(data["actual"]["nivelAgua"], 1)

    def test_cache_e_invalidacion(self):
        self.post()
        self.assertEqual(self.dashboard()["fuente"], "mongodb")
        self.assertEqual(self.dashboard()["fuente"], "redis")
        self.assertEqual(self.repo.queries, 1)
        self.post(temperatura=26)
        data = self.dashboard()
        self.assertEqual(data["fuente"], "mongodb")
        self.assertEqual(data["actual"]["temperatura"], 26)
        self.assertEqual(self.repo.queries, 2)

    def test_historial_maximo_y_aislamiento(self):
        for i in range(12):
            self.post(temperatura=i)
        self.post(deviceId="otro", temperatura=99)
        data = self.dashboard()
        self.assertEqual(len(data["historico"]), 10)
        self.assertEqual(data["actual"]["temperatura"], 11)
        self.assertEqual(self.dashboard("otro")["actual"]["temperatura"], 99)
        self.assertEqual(self.client.get("/api/devices").json()["devices"], ["esp32_1", "otro"])

    def test_sin_mediciones(self):
        self.assertIsNone(self.dashboard()["actual"])
        self.assertEqual(self.dashboard()["historico"], [])

    def test_health(self):
        self.assertEqual(self.client.get("/api/health").json(), {"mongodb":True,"redis":True})


if __name__ == "__main__":
    unittest.main()
