@echo off
rem Paints each port's people for the Port tab and the idle stage: the market keeper (the comprador), the ship master
rem (the shipwright), the Mayor and the port's own customs officer, at work in that port (Ports > port, roles keeper,
rem shipmaster, mayor, taxlady). Dressed, clean, the men as men. Only what is missing is painted. Run on BIGBOX.
rem   Queue_Port_Persona_Fill.bat                         every port (40 pictures)
rem   Queue_Port_Persona_Fill.bat --ports manila,saigon   just those ports        --count 2    --dry
cd /d "%~dp0"
set "PY=python"
where python >nul 2>nul || set "PY=py"
%PY% tools\taipan_pictures.py portpeople %*
echo.
pause
