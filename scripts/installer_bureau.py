"""Copie initiale uniquement. Ne synchronise jamais un dossier existant."""
from pathlib import Path
import secrets
import shutil
import subprocess
import sys

from start import windows_desktop

ROOT = Path(__file__).resolve().parents[1]


def install(source, desktop):
    dest = desktop / "SmartNetwork-Projet"
    dest.mkdir(exist_ok=False)
    ignore = shutil.ignore_patterns(".venv", "__pycache__", "node_modules", ".env*",
                                   "phase1", "offline.cjs", "*.sqlite*", "*.log")
    for folder in ("backend", "frontend", "data", "docs", "scripts", "reference"):
        shutil.copytree(source / folder, dest / folder, ignore=ignore)
    for name in ("compose.yaml", ".dockerignore", ".gitignore", ".gitattributes",
                 "README.md", "Lancer.cmd", "Demarrer.cmd"):
        shutil.copy2(source / name, dest / name)
    (dest / ".env").write_text("SMARTNETWORK_PASSWORD=" + secrets.token_hex(24) + "\n",
                               encoding="ascii")
    return dest


if __name__ == "__main__":
    try:
        destination = install(ROOT, windows_desktop())
    except FileExistsError as error:
        sys.exit(f"Dossier deja present. Aucun remplacement. Ouvrez {error.filename}")
    except OSError as error:
        sys.exit(f"Installation interrompue : {error}")
    print(f"Projet installe dans {destination}", flush=True)
    subprocess.run(["explorer.exe", str(destination)], check=False)
    sys.exit(subprocess.call(["cmd.exe", "/d", "/c", "Lancer.cmd"], cwd=destination))
