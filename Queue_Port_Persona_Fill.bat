@echo off
rem Paints each port's people for the Port tab and the idle stage: the market keeper (the comprador), the ship master
rem (the shipwright), the Mayor and the tax lady, each from their own profile (Admin, Cast and Voices, Port faces),
rem filed under Ports, roles keeper, shipmaster, mayor, taxlady. Dressed and clean. Only what is missing is painted.
rem Run on BIGBOX.
rem   Queue_Port_Persona_Fill.bat                         every port (40 pictures)
rem   Queue_Port_Persona_Fill.bat --ports manila,saigon   just those ports        --count 2    --dry
cd /d "%~dp0"
set "PY=python"
where python >nul 2>nul || set "PY=py"
%PY% tools\taipan_pictures.py portpeople %*
echo.
pause
