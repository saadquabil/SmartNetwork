"""Tests du contrat HTTP et de la compatibilité avec les données du rapport."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

try:
    from fastapi.testclient import TestClient
except (RuntimeError,ImportError):
    import asyncio
    from types import SimpleNamespace
    from test_studio import request

    class TestClient:
        """Adaptateur ASGI minimal en absence de httpx."""
        def __init__(self, app):
            self.app=app

        def close(self):
            pass

        def send(self,method,path,data=None):
            status,raw=asyncio.run(request(method,path,data))
            return SimpleNamespace(status_code=status,json=lambda:json.loads(raw))

        def get(self,path):
            return self.send("GET",path)

        def post(self,path,json):
            return self.send("POST",path,json)


ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "backend"), str(ROOT)]
from app.main import app
from app.models import Network
from reference import SmartNetwork_verification as reference
from scripts.start import copy_project


class NetworkTests(unittest.TestCase):
    def setUp(self):
        self.api = TestClient(app)
        self.addCleanup(self.api.close)
        self.data = json.loads((ROOT / "data" / "demo.json").read_text(encoding="utf-8"))

    def validate(self, data):
        return self.api.post("/api/v1/networks/validate", json=data)

    def test_health(self):
        self.assertEqual(self.api.get("/api/v1/health").json()["status"], "ok")

    def test_contract_files_are_current(self):
        docs = ROOT / "docs"
        self.assertEqual(app.openapi(), json.loads((docs / "openapi.json").read_text(encoding="utf-8")))
        self.assertEqual(Network.model_json_schema(),
                         json.loads((docs / "network.schema.json").read_text(encoding="utf-8")))

    def test_demo_matches_reference(self):
        data = self.api.get("/api/v1/demo").json()
        self.assertEqual(self.validate(data).json(), data)
        self.assertEqual([s["id"] for s in data["sites"]], list(reference.V))
        self.assertEqual({l["source"] + l["target"]: (l["cost_dh"], l["latency_ms"], l["capacity_mbps"])
                          for l in data["links"]},
                         {k: (cost * 1000, delay, cap) for k, (cost, delay, cap) in reference.DATA.items()})
        self.assertEqual({l["source"] + l["target"]: (l["price_dh"], l["extra_mbps"])
                          for l in data["offers"]},
                         {k: (price * 1000, delta) for k, (price, delta) in reference.OFFRES.items()})
        self.assertEqual(data["capacity_budget_dh"], 1000 * reference.B_CAP)
        self.assertEqual(data["resilience_budget_dh"], 1000 * reference.B_RES)

    def test_second_example_does_not_change_demo(self):
        data = json.loads((ROOT / "data" / "marrakech.json").read_text(encoding="utf-8"))
        validated = self.validate(data).json()
        self.assertEqual((len(validated["sites"]), len(validated["links"])), (6, 9))
        self.assertEqual(len(self.api.get("/api/v1/demo").json()["sites"]), 5)

    def test_long_ids_and_zero_budget(self):
        data = {"name": "Région", "sites": [{"id": "KEN", "name": "Kénitra"},
                                             {"id": "SITE_RBA", "name": "Rabat"}],
                "links": [dict(self.data["links"][0], source="KEN", target="SITE_RBA")],
                "capacity_budget_dh": 0}
        self.assertEqual(self.validate(data).status_code, 200)

    def test_duplicate_site(self):
        self.data["sites"].append(self.data["sites"][0])
        self.assertEqual(self.validate(self.data).status_code, 422)

    def test_unknown_or_loop(self):
        for target in ["A", "X"]:
            with self.subTest(target=target):
                self.data["links"][0]["target"] = target
                self.assertEqual(self.validate(self.data).status_code, 422)

    def test_reverse_edge_is_same_cable(self):
        self.data["links"].append(dict(self.data["links"][0], source="B", target="A"))
        self.assertEqual(self.validate(self.data).status_code, 422)

    def test_invalid_numbers(self):
        for key, value in [("cost_dh", 0), ("cost_dh", True), ("capacity_mbps", -2),
                           ("latency_ms", -1), ("latency_ms", "3")]:
            with self.subTest(field=key, value=value):
                initial = self.data["links"][0][key]
                self.data["links"][0][key] = value
                self.assertEqual(self.validate(self.data).status_code, 422)
                self.data["links"][0][key] = initial
        self.data["resilience_budget_dh"] = -1
        self.assertEqual(self.validate(self.data).status_code, 422)

    def test_offers(self):
        for source, target in [("A", "D"), ("B", "A")]:
            with self.subTest(offer=(source, target)):
                self.data["offers"].append(dict(self.data["offers"][0], source=source, target=target))
                self.assertEqual(self.validate(self.data).status_code, 422)
                self.data["offers"].pop()

    def test_coordinates(self):
        site = self.data["sites"][0]
        site.pop("longitude", None)
        site.update(latitude=32.2)
        self.assertEqual(self.validate(self.data).status_code, 422)
        site.update(longitude=200)
        self.assertEqual(self.validate(self.data).status_code, 422)
        site.update(longitude=-7.1)
        self.assertEqual(self.validate(self.data).status_code, 200)

    def test_unexpected_property(self):
        self.data["wrong"] = "!"
        self.assertEqual(self.validate(self.data).status_code, 422)


class InstallerTests(unittest.TestCase):
    def test_copy_without_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            src, desktop = Path(tmp) / "Projet extrait", Path(tmp) / "Bureau partagé"
            src.mkdir()
            desktop.mkdir()
            (src / "info").write_text("source")
            (src / ".venv").mkdir()
            dest = copy_project(src, desktop)
            self.assertEqual(dest, desktop / "SmartNetwork")
            self.assertFalse((dest / ".venv").exists())
            self.assertEqual(copy_project(dest, desktop), dest)
            (dest / "info").write_text("travail")
            with self.assertRaises(RuntimeError):
                copy_project(src, desktop)
            self.assertEqual((dest / "info").read_text(), "travail")


if __name__ == "__main__":
    unittest.main()
