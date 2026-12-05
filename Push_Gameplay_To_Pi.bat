@echo off
rem Gives the Pi (http://taipantrader.ledger) the gameplay numbers this PC has: ranks, rules (money, trading,
rem bank, customs, events...), goods, ports, ships, weather and difficulty. Run Sync_Gameplay_Settings.bat first to
rem take them from Crimson Ledger. The Pi keeps its own look, cast, voice, pictures, saves and family-friendly lock.
rem The Pi game is stopped (saving the game in progress), changed, and started again. Its old settings stay in
rem config/backups on the Pi.
setlocal
cd /d "%~dp0"
set "PI=madlively@192.168.1.69"
set "PY=python"
where python >nul 2>nul || set "PY=py"
echo Reading this PC's gameplay settings...
%PY% tools\apply_gameplay_settings.py --export "%TEMP%\taipan-gameplay.json"
if errorlevel 1 (echo Could not read this PC's settings. & pause & exit /b 1)
echo Sending them to the Pi...
scp -o BatchMode=yes "%TEMP%\taipan-gameplay.json" tools\apply_gameplay_settings.py %PI%:/tmp/
if errorlevel 1 (echo Could not reach the Pi. & pause & exit /b 1)
ssh -o BatchMode=yes %PI% "cp /tmp/apply_gameplay_settings.py ~/TaipanTrader/tools/ && cd ~/TaipanTrader && sudo systemctl stop taipantrader && python3 tools/apply_gameplay_settings.py /tmp/taipan-gameplay.json; sudo systemctl start taipantrader && sleep 3 && systemctl is-active taipantrader"
echo.
echo Done. Refresh http://taipantrader.ledger to play with the new numbers.
pause
endlocal
