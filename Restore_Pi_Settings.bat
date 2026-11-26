@echo off
rem Puts Taipan Trader's real settings back on the Pi (Admin > Game, Ratings, Economy, Cargo, Ports, Weather ...).
rem Use it when those pages lose Taipan Trader's own setup (Fireworks, Ironware, the jade look ...).
rem   1. Sends tools\restore_pi_settings.py and lists every saved copy of the Pi's settings, newest first, marking the
rem      ones the game accepts and which are Taipan Trader's own setup (10 ports, Opium named Fireworks).
rem   2. You press Enter to take the suggested one (the newest Taipan copy), or type another file name.
rem   3. Stops the game, saves the settings that are there now as config\backups\settings_before_restore_*.json on the
rem      Pi, puts the chosen copy back, starts the game. Nothing is deleted. Crimson Ledger is not touched.
rem Report: pi\restore_report.txt
setlocal EnableDelayedExpansion
cd /d "%~dp0"
set "PI=madlively@192.168.1.69"
set "PIDIR=/home/madlively/TaipanTrader"
set "GAME=http://192.168.1.69:8775"
set "LOG=%~dp0pi\restore_report.txt"
if not exist "%~dp0pi" mkdir "%~dp0pi"
echo Taipan Trader - restore the Pi settings  %DATE% %TIME% > "%LOG%"

echo [1/4] Sending the tool and listing the Pi's saved settings...
ssh -o BatchMode=yes -o ConnectTimeout=10 %PI% "mkdir -p %PIDIR%/tools && cat > %PIDIR%/tools/restore_pi_settings.py && echo SENT_OK" < "%~dp0tools\restore_pi_settings.py" >> "%LOG%" 2>&1
findstr /c:"SENT_OK" "%LOG%" >nul || goto failed
ssh -o BatchMode=yes %PI% "cd %PIDIR% && python3 tools/restore_pi_settings.py --list" > "%TEMP%\tt_restore_list.txt" 2>&1
type "%TEMP%\tt_restore_list.txt"
type "%TEMP%\tt_restore_list.txt" >> "%LOG%"
set "PICK="
for /f "tokens=1,* delims= " %%A in ('findstr /b /c:"SUGGEST: " "%TEMP%\tt_restore_list.txt"') do set "PICK=%%B"
echo.
if "!PICK!"=="none" set "PICK="
if defined PICK echo Suggested: !PICK!
set "WANT="
set /p "WANT=Press Enter to restore the suggested file, or type a file name from the list (or Q to quit): "
if /i "!WANT!"=="Q" goto cancelled
if defined WANT set "PICK=!WANT!"
if not defined PICK ( echo No Taipan copy was found. Nothing was changed. & goto end )

echo [2/4] Stopping the game...
ssh -o BatchMode=yes %PI% "sudo -n systemctl stop taipantrader" >> "%LOG%" 2>&1
echo [3/4] Restoring !PICK! ...
ssh -o BatchMode=yes %PI% "cd %PIDIR% && python3 tools/restore_pi_settings.py --restore '!PICK!'" >> "%LOG%" 2>&1
findstr /c:"RESTORE_OK" "%LOG%" >nul || goto failedstopped
echo [4/4] Starting the game...
ssh -o BatchMode=yes %PI% "sudo -n systemctl start taipantrader" >> "%LOG%" 2>&1
set /a TRIES=0
:waitpi
timeout /t 1 /nobreak >nul
powershell -NoProfile -Command "try { $null = Invoke-WebRequest -UseBasicParsing -TimeoutSec 3 %GAME%/api/info; exit 0 } catch { exit 1 }"
if not errorlevel 1 goto up
set /a TRIES+=1
if !TRIES! geq 30 goto down
goto waitpi
:up
findstr /b /c:"Restored " /c:"The settings that were there" "%LOG%"
echo.
echo Done. Hard-refresh http://taipantrader.ledger/admin (Ctrl+F5).
goto end
:down
ssh -o BatchMode=yes %PI% "journalctl -u taipantrader -n 40 --no-pager" >> "%LOG%" 2>&1
echo The settings were restored but the game did not come back. The reason is in pi\restore_report.txt
goto end
:failedstopped
ssh -o BatchMode=yes %PI% "sudo -n systemctl start taipantrader" >> "%LOG%" 2>&1
echo Not restored (see pi\restore_report.txt). The game was started again with the settings it had.
goto end
:cancelled
echo Cancelled. Nothing was changed.
goto end
:failed
echo Could not reach the Pi. Nothing was changed. See pi\restore_report.txt
:end
echo Report: %LOG%
echo.
pause
endlocal
