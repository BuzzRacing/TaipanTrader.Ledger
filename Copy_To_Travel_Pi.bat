@echo off
rem Makes a DISPOSABLE TRAVEL COPY of Crimson Ledger and Atomic Ledger on mediabox (192.168.1.68).
rem   1. Copies both game folders from mad-pihole (192.168.1.69) to mediabox, game in progress included.
rem      mad-pihole is only read: its games keep running and nothing there changes.
rem   2. Installs the two services on mediabox: Crimson on :8765, Atomic on :8766, shown to players as
rem      http://mediabox.local:8765 and :8766. Their picture/video queues are paused (the farm stays home).
rem   3. Optionally pauses the downloaders (qBittorrent, Sonarr, Radarr, Prowlarr, LazyLibrarian) for the trip.
rem Refuses to run if mediabox already has either game folder.
rem Next: Travel_WiFi_Setup.bat. Coming home: Bring_Home_Replays.bat, then Remove_Travel_Copy.bat.
rem Report: pi\travel\copy_report.txt
setlocal EnableDelayedExpansion
cd /d "%~dp0"
set "SRC=madlively@192.168.1.69"
set "DST=madlively@192.168.1.68"
set "SSHO=-o BatchMode=yes -o ConnectTimeout=30 -o ServerAliveInterval=15 -o ServerAliveCountMax=4"
set "LOG=%~dp0pi\travel\copy_report.txt"
echo Travel copy to mediabox  %DATE% %TIME% > "%LOG%"

echo [1/5] Reaching both Pis...
ssh -n %SSHO% %SRC% "test -f ~/SeaTrader/server.py && test -f ~/AtomicLedger/server.py && echo READY" > "%TEMP%\tr_src.txt" 2>> "%LOG%"
set "S=" & set /p S=<"%TEMP%\tr_src.txt"
if not "%S%"=="READY" (echo mad-pihole could not be reached, or a game folder is missing there. Nothing was changed. & echo SOURCE NOT READY>> "%LOG%" & goto end)
ssh -n %SSHO% %DST% "if [ -f ~/travel/COPY_IN_PROGRESS ]; then echo RESUME; elif [ -e ~/SeaTrader ] || [ -e ~/AtomicLedger ]; then echo HAS_GAMES; else echo EMPTY; fi" > "%TEMP%\tr_dst.txt" 2>> "%LOG%"
set "D=" & set /p D=<"%TEMP%\tr_dst.txt"
if "%D%"=="HAS_GAMES" (echo mediabox already has a game folder. Run Remove_Travel_Copy.bat first. Nothing was changed. & echo DEST HAS GAMES>> "%LOG%" & goto end)
if "%D%"=="RESUME" (echo   An unfinished travel copy is on mediabox; this run finishes it. & echo RESUMING>> "%LOG%" & goto space)
if not "%D%"=="EMPTY" (echo mediabox could not be reached. Nothing was changed. & echo DEST NOT REACHED>> "%LOG%" & goto end)
:space

echo [2/5] Checking space on mediabox...
ssh -n %SSHO% %SRC% "du -sk --exclude=__pycache__ ~/SeaTrader ~/AtomicLedger | awk '{s+=$1} END {print s}'" > "%TEMP%\tr_need.txt" 2>> "%LOG%"
ssh -n %SSHO% %DST% "df -k --output=avail ~ | tail -1" > "%TEMP%\tr_free.txt" 2>> "%LOG%"
set "NEED=" & set /p NEED=<"%TEMP%\tr_need.txt"
set "FREE=" & set /p FREE=<"%TEMP%\tr_free.txt"
set "NEED=%NEED: =%" & set "FREE=%FREE: =%"
set /a NEEDMB=NEED/1024, FREEMB=FREE/1024
echo Need about %NEEDMB% MB, mediabox has %FREEMB% MB free.>> "%LOG%"
echo   Need about %NEEDMB% MB, mediabox has %FREEMB% MB free.
set /a SPARE=FREEMB-NEEDMB
if %SPARE% lss 3072 (echo Not enough room on mediabox ^(want 3 GB spare^). Nothing was changed. & echo NOT ENOUGH SPACE>> "%LOG%" & goto end)

echo.
echo This copies both games to mediabox. The games on mad-pihole keep running, untouched.
choice /c YN /m "Make the travel copy now"
if errorlevel 2 (echo Cancelled.>> "%LOG%" & echo Cancelled. Nothing was changed. & goto end)

echo [3/5] Copying the games (about %NEEDMB% MB through this PC, several minutes)...
rem COPY_IN_PROGRESS lets a rerun finish an interrupted copy; copied_<game> marks a game that arrived whole.
call :dstssh "mkdir -p ~/travel && touch ~/travel/COPY_IN_PROGRESS && echo MARKED"
if not "%DSTOUT%"=="MARKED" (echo mediabox stopped answering. Run this again to carry on. & echo COULD NOT MARK>> "%LOG%" & goto end)
set "COPYFAIL="
for %%G in (SeaTrader AtomicLedger) do if not defined COPYFAIL call :copygame %%G
if defined COPYFAIL (echo The copy of %COPYFAIL% did not finish after 3 tries. Run this again to carry on. See pi\travel\copy_report.txt & echo COPY FAILED %COPYFAIL%>> "%LOG%" & goto end)

echo [4/5] Installing the services on mediabox...
ssh %SSHO% %DST% "tr -d '\r' | bash -s -- mad-pihole" < "%~dp0pi\travel\install_travel.sh" >> "%LOG%" 2>&1
findstr /c:"INSTALL_OK" "%LOG%" >nul || (echo Installing the services failed. See pi\travel\copy_report.txt & goto end)

set /a TRIES=0
:waitgames
timeout /t 1 /nobreak >nul
curl.exe -s -f -o nul --max-time 3 http://192.168.1.68:8765/api/info && curl.exe -s -f -o nul --max-time 3 http://192.168.1.68:8766/api/info && goto gamesup
set /a TRIES+=1
if !TRIES! geq 30 (echo The games did not answer on mediabox. See pi\travel\copy_report.txt & echo GAMES DID NOT ANSWER>> "%LOG%" & ssh -n %SSHO% %DST% "journalctl -u seatrader -u atomicledger -n 40 --no-pager" >> "%LOG%" 2>&1 & goto end)
goto waitgames
:gamesup
echo Both games answer on 192.168.1.68.>> "%LOG%"
curl.exe -s -f -o nul --max-time 5 http://mediabox.local:8765/api/info && (echo mediabox.local works from this PC.>> "%LOG%") || (echo mediabox.local did NOT answer from this PC.>> "%LOG%")

echo [5/5] The downloaders
choice /c YN /m "Pause qBittorrent, Sonarr, Radarr, Prowlarr and LazyLibrarian for the trip (Jellyfin stays on)"
if errorlevel 2 (echo Downloaders left running.>> "%LOG%" & goto done)
ssh %SSHO% %DST% "tr -d '\r' | bash -s" < "%~dp0pi\travel\pause_downloaders.sh" >> "%LOG%" 2>&1
findstr /c:"PAUSE_OK" "%LOG%" >nul && (echo   Downloaders paused.) || (echo   Pausing the downloaders failed; see the report.)

:done
echo TRAVEL_COPY_DONE>> "%LOG%"
echo.
echo Done. On mediabox now:
echo     Crimson Ledger   http://mediabox.local:8765   (at home also http://192.168.1.68:8765)
echo     Atomic Ledger    http://mediabox.local:8766
echo Next: Travel_WiFi_Setup.bat
goto end

:copygame
rem Copies one game, up to 3 tries. A game already marked copied_<game> is skipped; a partial one is cleared first.
set "G=%~1"
call :dstssh "if [ -f ~/travel/copied_%G% ]; then echo DONE; else rm -rf /home/madlively/%G% && echo TODO; fi"
if "%DSTOUT%"=="DONE" (echo   %G%: already on mediabox, skipped. & echo %G% already copied>> "%LOG%" & exit /b 0)
if not "%DSTOUT%"=="TODO" (set "COPYFAIL=%G%" & exit /b 1)
for /l %%t in (1,1,3) do if not defined COPIED_%G% call :tarpipe %G% %%t
if not defined COPIED_%G% set "COPYFAIL=%G%"
exit /b

:tarpipe
echo   %1 (try %2 of 3)...
if not "%2"=="1" (timeout /t 20 /nobreak >nul & call :dstssh "rm -rf /home/madlively/%1 && echo CLEARED")
ssh -n %SSHO% %SRC% "tar -cf - -C /home/madlively --exclude=__pycache__ --exclude=.git %1" | ssh %SSHO% %DST% "tar -xf - -C /home/madlively && touch ~/travel/copied_%1 && echo COPY_OK_%1_%2" >> "%LOG%" 2>&1
findstr /c:"COPY_OK_%1_%2" "%LOG%" >nul && set "COPIED_%1=1"
exit /b

:dstssh
rem Runs one command on mediabox, up to 3 tries 15 s apart (a busy SD card can stall the SSH handshake).
rem Its first line of output lands in DSTOUT; empty means mediabox never answered.
set "DSTOUT="
for /l %%t in (1,1,3) do if not defined DSTOUT (
  ssh -n %SSHO% %DST% %1 > "%TEMP%\tr_x.txt" 2>> "%LOG%"
  set /p DSTOUT=<"%TEMP%\tr_x.txt"
  if not defined DSTOUT timeout /t 15 /nobreak >nul
)
exit /b

:end
echo Report: %LOG%
echo.
pause
endlocal
