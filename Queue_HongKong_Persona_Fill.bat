@echo off
rem Queue_Port_Persona_Fill.bat for Hong Kong only: its market keeper, ship master, Mayor and customs officer.
rem Only what is missing is painted. Run on BIGBOX. Extra options pass through, e.g.  --count 2   or   --dry
cd /d "%~dp0"
set "PY=python"
where python >nul 2>nul || set "PY=py"
%PY% tools\taipan_pictures.py portpeople --ports hongkong %*
echo.
pause
