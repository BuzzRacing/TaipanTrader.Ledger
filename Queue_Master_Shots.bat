@echo off
rem Paints wide 16:9 WALLPAPER shots: one cast member alone in a dramatic scene of their own world, dressed
rem (Personas > name, role wallpaper, tagged master-shot). The Accounting Ledger lays them under its pages.
rem Default: the ten the Ledger and Dashboard use. Only what is missing is painted. Run on BIGBOX.
rem   Queue_Master_Shots.bat --who bosun,pirate,narrator     other people        --count 2    --dry
cd /d "%~dp0"
set "PY=python"
where python >nul 2>nul || set "PY=py"
%PY% tools\taipan_pictures.py wallpapers %*
echo.
pause
