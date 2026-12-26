@echo off
setlocal
cd /d "%~dp0"
docker info --format "{{.ServerVersion}}" >nul
if errorlevel 1 (
  echo Acces au moteur Docker impossible. Verifiez Docker Desktop et les droits de cette session.
  pause
  exit /b 1
)
echo [1/3] Demarrage de PostgreSQL et verification de sa disponibilite...
docker compose up -d --wait postgres
if errorlevel 1 goto erreur
echo [2/3] Demarrage de FastAPI et React...
docker compose up --build --wait
if errorlevel 1 goto erreur
echo [3/3] Verification des tables et de la connexion PostgreSQL depuis FastAPI...
docker compose exec -T backend python -m app.check_postgres
if errorlevel 1 goto erreur
echo SmartNetwork : http://127.0.0.1:5173
start "" "http://127.0.0.1:5173"
exit /b 0
:erreur
echo Echec du demarrage ou du controle de la base.
docker compose ps
docker compose logs --tail 20
pause
exit /b 1
