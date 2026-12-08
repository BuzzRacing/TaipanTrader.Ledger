@echo off
rem Deletes the disposable travel copy from mediabox (192.168.1.68) and undoes the trip setup:
rem   stops and removes the two game services, deletes ~/SeaTrader and ~/AtomicLedger on mediabox,
rem   starts the paused downloaders again, removes the travel Wi-Fi networks and the backup hotspot.
rem Only works on a copy made by Copy_To_Travel_Pi.bat (~/travel/TRAVEL_COPY), with mediabox on its cable.
rem Never touches mad-pihole or the home games. Run Bring_Home_Replays.bat first.
rem Report: pi\travel\remove_report.txt
setlocal
cd /d "%~dp0"
set "DST=madlively@192.168.1.68"
set "SSHO=-o BatchMode=yes -o ConnectTimeout=10"
set "LOG=%~dp0pi\travel\remove_report.txt"
echo Remove travel copy  %DATE% %TIME% > "%LOG%"

ssh -n %SSHO% %DST% "(test -f ~/travel/TRAVEL_COPY || test -f ~/travel/COPY_IN_PROGRESS) && echo READY" > "%TEMP%\tr_r.txt" 2>> "%LOG%"
set "S=" & set /p S=<"%TEMP%\tr_r.txt"
if not "%S%"=="READY" (echo mediabox could not be reached, or holds no travel copy. Nothing was deleted. & echo NOT READY>> "%LOG%" & goto end)

set "ARCHIVED=1"
dir /ad /b "D:\SeaTrader_TravelArchive" 2>nul | findstr . >nul || set "ARCHIVED="
dir /ad /b "D:\AtomicLedger_TravelArchive" 2>nul | findstr . >nul || set "ARCHIVED="
if not defined ARCHIVED (
  echo.
  echo No travel archive found on this PC. The travel replays have NOT been brought home.
  choice /c NY /m "Delete the travel copy anyway, losing its replays"
  if errorlevel 2 (echo deleting without an archive, by choice>> "%LOG%") else (echo Cancelled. Run Bring_Home_Replays.bat first. & echo cancelled: no archive>> "%LOG%" & goto end)
)

echo.
echo This will be deleted on mediabox (it cannot be undone):
ssh -n %SSHO% %DST% "cat ~/travel/TRAVEL_COPY 2>/dev/null | head -2 || echo unfinished travel copy; du -sh ~/SeaTrader ~/AtomicLedger 2>/dev/null"
echo   plus the two game services, the travel Wi-Fi networks and the backup hotspot.
echo The paused downloaders are started again. mad-pihole and the home games are not touched.
choice /c NY /m "Delete the travel copy now"
if not errorlevel 2 (echo Cancelled. Nothing was deleted. & echo cancelled>> "%LOG%" & goto end)

ssh %SSHO% %DST% "tr -d '\r' | bash -s" < "%~dp0pi\travel\remove_travel.sh" >> "%LOG%" 2>&1
type "%LOG%"
findstr /c:"REMOVE_OK" "%LOG%" >nul && (echo. & echo Travel copy removed.) || (echo. & echo Removal did not finish; see the report above.)

:end
echo Report: %LOG%
echo.
pause
endlocal
