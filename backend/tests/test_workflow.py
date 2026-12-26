"""Parcours de démonstration sur une base temporaire, sans port réseau."""
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
from app import studio
from app.main import app


class Workflow(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        for change in (patch.object(studio, "DSN", None),
                       patch.dict(os.environ, SMARTNETWORK_DB=tmp.name + "/demo.sqlite")):
            change.start()
            self.addCleanup(change.stop)
        self.client = TestClient(app, base_url="http://testserver/api/v1/")
        self.addCleanup(self.client.close)
        self.network = self.client.get("demo").json()
        self.params = dict(network=self.network, mode="kruskal", source="A", target="E", index=2)

    def post(self, endpoint, params):
        response = self.client.post(endpoint, json=params)
        self.assertEqual(response.status_code, 200, response.text[:300])
        return response.json()

    def test_construction_failure_restore_flow(self):
        tree = self.post("simulate", self.params)
        self.assertCountEqual(tree["built"], ["A:B","B:C","C:D","D:E","A:E"])
        self.assertIn("66000 DH", tree["notes"][1])
        self.params.update(mode="dijkstra", built=tree["built"])
        route = self.post("simulate", self.params)
        self.assertEqual(route["links"], ["A:E"])
        self.assertIn("11 ms", route["rows"][0]["detail"])
        self.params["mode"] = "flow"
        flow = self.post("simulate", self.params)
        self.assertEqual([r["value"] for r in flow["rows"]], [8,10,12,12])
        self.assertCountEqual(flow["links"], ["A:B","B:C"])
        self.params["built"] = []
        full = self.post("simulate", self.params)
        self.assertEqual(full["rows"][0]["value"], 14)
        self.assertEqual(full["rows"][-1]["value"], 18)
        for result in [tree,route,flow,full]:
            pdf = self.client.post("report?name=Demo",json=result)
            self.assertTrue(pdf.content.startswith(b"%PDF-"))
        self.assertEqual(self.client.get("demo").json(), self.network)

    def test_snapshot_replay(self):
        self.params.update(mode="dijkstra", built=self.post("simulate", self.params)["built"])
        sid = self.post("scenarios", self.params)["id"]
        path = "scenarios/" + sid
        # Un autre processus recharge la base depuis le disque, sans état partagé.
        probe = "from app.studio import read_scenario; import sys; assert read_scenario(sys.argv[1]).index == 2"
        env = os.environ.copy()
        env.pop("SMARTNETWORK_DATABASE_URL", None)
        subprocess.run([sys.executable, "-c", probe, sid], cwd=ROOT / "backend", env=env, check=True)
        self.network["name"] = "modifié"
        with TestClient(app, base_url="http://testserver/api/v1/") as other:
            self.assertEqual(other.get("scenarios").json()[0]["id"],sid)
            restored = other.get(path).json()
            self.assertNotEqual(restored["network"]["name"], self.network["name"])
            self.assertEqual(self.post("simulate", restored)["links"], ["A:E"])
            self.assertTrue(other.delete(path).is_success)
            self.assertEqual(other.get(path).status_code,404)

    def test_reject_unbuilt_or_unknown(self):
        self.params.update(mode="dijkstra", built=["A:B"])
        for selection in [["A:B"], ["C:D","C:D"], ["C:D","A:Z"]]:
            self.params["built"] = selection
            for path in ["simulate","scenarios"]:
                self.assertEqual(self.client.post(path,json=self.params).status_code,422)

    def test_compiled_dependencies(self):
        with TestClient(app) as browser:
            html = browser.get("/").text
            for path in ["/vendor/leaflet.js","/vendor/leaflet.css","/vendor/plotly-basic.min.js"]:
                self.assertIn(path,html)
                self.assertGreater(len(browser.get(path).content),1000)
            self.assertTrue(browser.get("/vendor/images/marker-icon.png").is_success)
