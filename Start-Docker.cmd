@echo off
setlocal
cd /d "%~dp0"
docker compose up -d --build --wait
if errorlevel 1 goto failed
echo Open this private address in your browser. Do not share it.
docker compose exec -T app cat /tmp/accuup-url
pause
exit /b 0
:failed
echo Check Docker Desktop, then run docker compose logs app.
pause
exit /b 1
