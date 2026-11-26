@echo off
rem Sends this PC's image-generator settings (config\imagegen.json) to Taipan Trader on the Pi.
rem Deploy_To_Pi.bat never overwrites the Pi's config folder, so a change of image model needs this.
rem The Pi's old file is kept as config\backups\imagegen.<date>.json. No restart is needed:
rem the game reads the file each time it makes a picture.
rem Report: pi\image_model_report.txt
setlocal
cd /d "%~dp0"
set "PI=madlively@192.168.1.69"
set "PIDIR=/home/madlively/TaipanTrader"
set "LOG=%~dp0pi\image_model_report.txt"
echo Taipan Trader - image model to the Pi  %DATE% %TIME% > "%LOG%"

if not exist "%~dp0config\imagegen.json" goto nofile

ssh -o BatchMode=yes -o ConnectTimeout=10 %PI% "mkdir -p %PIDIR%/config/backups && if [ -e %PIDIR%/config/imagegen.json ]; then cp %PIDIR%/config/imagegen.json %PIDIR%/config/backups/imagegen.$(date +%%Y%%m%%d-%%H%%M%%S).json; fi; cat > %PIDIR%/config/imagegen.json.new && python3 -c \"import json,sys; json.load(open(sys.argv[1]))\" %PIDIR%/config/imagegen.json.new && mv %PIDIR%/config/imagegen.json.new %PIDIR%/config/imagegen.json && echo IMAGEGEN_SENT && grep workflow %PIDIR%/config/imagegen.json" < "%~dp0config\imagegen.json" >> "%LOG%" 2>&1
findstr /c:"IMAGEGEN_SENT" "%LOG%" >nul || goto failed

echo.
echo Done. Taipan Trader on the Pi now uses the same image settings as this PC.
goto end

:nofile
echo config\imagegen.json is missing on this PC.>> "%LOG%"
echo config\imagegen.json is missing on this PC.
goto end
:failed
echo SEND FAILED.>> "%LOG%"
echo Could not update the Pi; it keeps its old image settings. See pi\image_model_report.txt.
goto end

:end
echo Report: %LOG%
echo.
if not defined TT_NOPAUSE pause
endlocal
