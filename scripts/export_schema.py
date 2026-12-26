"""Régénérer les contrats après une modification de l'API."""
import json
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "backend"))
from app.main import app, Network  # noqa: E402


def write(name: str, data: dict) -> None:
    (root / "docs" / name).write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


if __name__ == "__main__":
    write("openapi.json", app.openapi())
    write("network.schema.json", Network.model_json_schema())
