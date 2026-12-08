@echo off
rem After the trip: copies the travel games' replays and game records from mediabox (192.168.1.68) to this PC.
rem   Replays:      journal\games   (every action and the monthly snapshots)
rem   Game records: saves           (finished games, the game in progress, certificates)
rem   Not copied:   pictures, videos, voice clips, uploads
rem Into D:\SeaTrader_TravelArchive\<date> and D:\AtomicLedger_TravelArchive\<date>, kept apart from the home games.
rem Changes nothing on mediabox. Safe to run again (each run gets its own dated folder).
rem Report: pi\travel\bring_home_report.txt
setlocal
cd /d "%~dp0"
set "DST=madlively@192.168.1.68"
set "SSHO=-o BatchMode=yes -o ConnectTimeout=10 -o ServerAliveInterval=15 -o ServerAliveCountMax=4"
set "LOG=%~dp0pi\travel\bring_home_report.txt"
for /f %%d in ('powershell -NoProfile -Command "Get-Date -Format yyyy-MM-dd_HHmm"') do set "STAMP=%%d"
echo Bring home travel replays  %DATE% %TIME% > "%LOG%"

ssh -n %SSHO% %DST% "test -f ~/travel/TRAVEL_COPY && echo READY" > "%TEMP%\tr_b.txt" 2>> "%LOG%"
set "S=" & set /p S=<"%TEMP%\tr_b.txt"
if not "%S%"=="READY" (echo mediabox could not be reached, or holds no travel copy. Nothing was copied. & echo NOT READY>> "%LOG%" & goto end)

set "FAILED="
for %%G in (SeaTrader AtomicLedger) do call :one %%G
if defined FAILED (echo.& echo Something did not copy; see the report. Do NOT run Remove_Travel_Copy.bat yet.) else (echo BRING_HOME_DONE>> "%LOG%" & echo.& echo All copied. Remove_Travel_Copy.bat can now delete the travel copy.)
goto end

:one
set "G=%~1"
set "DEST=D:\%G%_TravelArchive\%STAMP%"
echo Copying %G% replays and records to %DEST% ...
mkdir "%DEST%" 2>nul
ssh %SSHO% %DST% "cd ~/%G% && tar -cf - journal/games saves" | tar -xf - -C "%DEST%" 2>> "%LOG%"
if not exist "%DEST%\saves\current.json" (set "FAILED=1" & echo %G%: FAILED, no saves arrived>> "%LOG%" & echo   %G%: FAILED & exit /b)
for /f %%n in ('dir /ad /b "%DEST%\journal\games" 2^>nul ^| find /c /v ""') do set "NGAMES=%%n"
for /f %%n in ('dir /a-d /b "%DEST%\saves" 2^>nul ^| find /c /v ""') do set "NSAVES=%%n"
echo %G%: %NGAMES% replays, %NSAVES% save files in %DEST%>> "%LOG%"
echo   %G%: %NGAMES% replays, %NSAVES% save files.
exit /b

:end
echo Report: %LOG%
echo.
pause
endlocal
