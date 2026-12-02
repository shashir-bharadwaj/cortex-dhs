@echo off
rem Shows container status and the latest backend log lines.
cd /d "%~dp0"
echo === Containers ===
docker compose -f docker-compose.yml ps
echo.
echo === Bundle version ===
type images\VERSION.txt
echo.
echo === Last 20 backend log lines ===
docker compose -f docker-compose.yml logs --tail 20 backend
pause
