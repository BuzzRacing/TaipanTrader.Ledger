@echo off
rem Paints Taipan pictures for the Admin rooms whose keeper is a man (customs, shipyard, gazette).
rem Add --deck ROOM to paint another room, or --dry to see the prompts.
setlocal
cd /d "%~dp0"
set "PY=python"
where python >nul 2>nul || set "PY=py"
if "%~1"=="" (
  %PY% -u tools\queue_admin_persona_headers.py --replace --server http://127.0.0.1:8775 --deck rules --deck system --deck company
) else (
  %PY% -u tools\queue_admin_persona_headers.py %*
)
set "RESULT=%ERRORLEVEL%"
if "%~1"=="" pause
exit /b %RESULT%
