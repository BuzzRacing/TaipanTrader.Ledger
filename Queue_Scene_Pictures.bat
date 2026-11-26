@echo off
rem Paints the picture behind every game moment (from Atomic Ledger's scene set): title, loading, storm, typhoon,
rem battle, pirates, wreck, customs seizure, robbery, victory, at sea and the market, each as a background and an
rem event (Scenes, 24 pictures). Clean. Only what is missing is painted. Run on BIGBOX.
rem Extra options pass through, e.g.  --count 2   or   --dry
cd /d "%~dp0"
set "PY=python"
where python >nul 2>nul || set "PY=py"
%PY% tools\taipan_pictures.py scenes %*
echo.
pause
