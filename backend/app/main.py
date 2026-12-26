"""Serveur local SmartNetwork."""
from pathlib import Path

from fastapi import FastAPI, HTTPException
from .examples import example
from fastapi.staticfiles import StaticFiles

from .models import Network
from .studio import router

ROOT = Path(__file__).resolve().parents[2]
DIST = ROOT / "frontend" / "dist"
app = FastAPI(
    title="SmartNetwork",
    version="0.9.0",
    description="Données réseau en DH, ms et Mbit/s. Conception et simulation.",
    redoc_url=None,
)
app.include_router(router)
DEMO = Network.model_validate_json((ROOT / "data" / "demo.json").read_bytes())


@app.get("/api/v1/health", summary="Tester la disponibilité de l’API")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "SmartNetwork", "version": app.version}


@app.get("/api/v1/demo", summary="Charger les cinq sites du rapport")
def demo() -> Network:
    return DEMO


@app.get("/api/v1/examples/{size}", summary="Charger un corridor de 10, 50 ou 100 sites")
def corridor(size: int) -> Network:
    if size not in (10,50,100):
        raise HTTPException(404, "Choisir 10, 50 ou 100 sites.")
    return example(size)


@app.post("/api/v1/networks/validate", summary="Vérifier un réseau sans l’enregistrer")
def validate_network(network: Network) -> Network:
    return network


# En développement Vite relaie les requêtes /api vers FastAPI.
# Dans l'archive prête à lancer, le serveur fournit aussi l'interface compilée.
if (DIST / "index.html").is_file():
    app.mount("/", StaticFiles(directory=DIST, html=True), name="interface")
