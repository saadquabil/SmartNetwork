"""Démarrage local sans installation globale. Python 3.10 ou plus récent."""
import argparse
import ctypes
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import threading
import time
from urllib.request import urlopen
import webbrowser

ROOT = Path(__file__).resolve().parents[1]


def windows_desktop() -> Path:
    """Demander le vrai dossier Bureau à Windows, y compris après redirection."""
    if os.name != "nt":
        raise RuntimeError("L’option --desktop est réservée à Windows.")
    buf = ctypes.create_unicode_buffer(260)
    # CSIDL_DESKTOPDIRECTORY = 0x10, dossier de l'utilisateur courant.
    result = ctypes.windll.shell32.SHGetFolderPathW(None, 0x10, None, 0, buf)
    if result != 0 or not buf.value or not Path(buf.value).is_dir():
        raise RuntimeError("Bureau introuvable. Extraire SmartNetwork sur le Bureau et lancer Demarrer.cmd.")
    return Path(buf.value)


def copy_project(source: Path, desktop: Path) -> Path:
    destination = desktop / "SmartNetwork"
    if source.resolve() == destination.resolve():
        return source
    if destination.exists() or destination.is_symlink():
        raise RuntimeError(
            f"Le dossier {destination} existe déjà. Aucun fichier remplacé. "
            "Utilisez Demarrer.cmd dans le dossier existant ou déplacez-le avant l’installation."
        )
    if source.resolve() in destination.resolve().parents:
        raise RuntimeError("La destination se trouve dans la source. Déplacez le dossier extrait.")
    skip = shutil.ignore_patterns(
        ".git", ".venv", "node_modules", "__pycache__", "*.log", ".env", ".pytest_cache"
    )
    return shutil.copytree(source, destination, ignore=skip)


def prepare(root: Path) -> Path:
    """N'installer que les dépendances d'exécution dans un environnement privé."""
    venv = root / ".venv"
    python = venv / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    if not python.exists():
        print("Création de l’environnement Python du projet…", flush=True)
        subprocess.run([sys.executable, "-m", "venv", str(venv)], check=True)
    requirements = root / "backend" / "requirements.txt"
    marker = venv / "smartnetwork-installed.txt"
    if not marker.is_file() or marker.read_bytes() != requirements.read_bytes():
        print("Installation des dépendances dans .venv…", flush=True)
        subprocess.run([str(python), "-m", "pip", "--disable-pip-version-check", "install",
                        "-r", str(requirements)], check=True)
        shutil.copyfile(requirements, marker)
    return python


def open_browser(url: str) -> None:
    for _ in range(60):
        try:
            with urlopen(url + "/api/v1/health", timeout=1) as result:
                if result.status == 200 and b"SmartNetwork" in result.read():
                    webbrowser.open(url)
                    return
        except OSError:
            pass
        time.sleep(0.25)


def main() -> None:
    parser = argparse.ArgumentParser(description="SmartNetwork en local")
    parser.add_argument("--desktop", action="store_true", help="Copier le projet sur le Bureau Windows")
    parser.add_argument("--no-browser", action="store_true", help="Ne pas ouvrir le navigateur")
    parser.add_argument("--port", type=int, default=8000, help="Port HTTP local préféré")
    args = parser.parse_args()
    if sys.version_info < (3, 10):
        raise RuntimeError("Python 3.10 minimum. Python 3.12 est recommandé.")
    if not (ROOT / "frontend" / "dist" / "index.html").is_file():
        raise RuntimeError("Interface non compilée. Dans frontend, exécuter npm ci puis npm run build.")
    root = copy_project(ROOT, windows_desktop()) if args.desktop else ROOT
    print(f"Dossier de travail : {root}", flush=True)
    python = prepare(root)
    with socket.socket() as test:
        try:
            test.bind(("127.0.0.1", args.port))
        except OSError:
            test.bind(("127.0.0.1", 0))
        port = test.getsockname()[1]
    url = f"http://127.0.0.1:{port}"
    print(f"Ouvrir {url} dans le navigateur. Arrêt avec Ctrl+C.", flush=True)
    if not args.no_browser:
        threading.Thread(target=open_browser, args=(url,), daemon=True).start()
    subprocess.run([str(python), "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1",
                    "--port", str(port)], cwd=root / "backend", check=True)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
    except (OSError, RuntimeError, subprocess.CalledProcessError) as exc:
        print(f"SmartNetwork — {exc}", file=sys.stderr)
        sys.exit(1)
